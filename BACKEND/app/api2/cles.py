"""
Clés API des solutions clientes (ex. la solution du chef) et compteur d'utilisation.

- Une clé est générée une seule fois et montrée une seule fois : on ne garde que son empreinte (SHA-256).
- Le compteur ne contient aucune donnée personnelle : quelle clé, quelle API, réussi ou non, durée.
- Une limite de requêtes par minute protège le serveur et le quota Groq.
"""

import hashlib
import os
import secrets
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from app.models.database import get_connection, get_cursor

PREFIXE_CLE = "cs_live_"
LIMITE_PAR_MINUTE = int(os.getenv("API2_LIMITE_PAR_MINUTE", "30"))

entete_cle = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Clé API fournie par CniScan à la solution cliente.",
)


def init_tables_cles() -> None:
    """Crée les tables si elles n'existent pas encore. Sans effet sur une base déjà prête."""
    conn = get_connection()
    cursor = get_cursor(conn)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cles_api (
            id SERIAL PRIMARY KEY,
            nom TEXT NOT NULL,
            prefixe TEXT NOT NULL,
            empreinte TEXT NOT NULL UNIQUE,
            actif BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            derniere_utilisation TIMESTAMPTZ
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usage_api (
            id BIGSERIAL PRIMARY KEY,
            cle_id INTEGER NOT NULL REFERENCES cles_api(id) ON DELETE CASCADE,
            api TEXT NOT NULL,
            succes BOOLEAN NOT NULL,
            code_http INTEGER NOT NULL,
            duree_ms INTEGER NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_usage_api_cle ON usage_api(cle_id, created_at)")
    conn.commit()
    cursor.close()
    conn.close()


def _empreinte(cle: str) -> str:
    return hashlib.sha256(cle.encode()).hexdigest()


def creer_cle(nom: str) -> dict:
    """Crée une clé et la renvoie en clair : c'est la seule fois où elle est visible."""
    cle = PREFIXE_CLE + secrets.token_urlsafe(32)
    conn = get_connection()
    cursor = get_cursor(conn)
    cursor.execute(
        "INSERT INTO cles_api (nom, prefixe, empreinte) VALUES (%s, %s, %s) RETURNING id, created_at",
        (nom, cle[:12], _empreinte(cle)),
    )
    ligne = cursor.fetchone()
    conn.commit()
    cursor.close()
    conn.close()
    return {"id": ligne["id"], "nom": nom, "cle": cle, "prefixe": cle[:12], "created_at": ligne["created_at"]}


def lister_cles() -> list[dict]:
    conn = get_connection()
    cursor = get_cursor(conn)
    cursor.execute("""
        SELECT c.id, c.nom, c.prefixe, c.actif, c.created_at, c.derniere_utilisation,
               COUNT(u.id) AS appels_total,
               COUNT(u.id) FILTER (WHERE u.succes) AS appels_reussis,
               COUNT(u.id) FILTER (WHERE u.created_at >= NOW() - INTERVAL '30 days') AS appels_30_jours
        FROM cles_api c
        LEFT JOIN usage_api u ON u.cle_id = c.id
        GROUP BY c.id
        ORDER BY c.created_at DESC
    """)
    lignes = [dict(ligne) for ligne in cursor.fetchall()]
    cursor.close()
    conn.close()
    return lignes


def changer_statut_cle(cle_id: int, actif: bool) -> bool:
    conn = get_connection()
    cursor = get_cursor(conn)
    cursor.execute("UPDATE cles_api SET actif = %s WHERE id = %s RETURNING id", (actif, cle_id))
    trouvee = cursor.fetchone() is not None
    conn.commit()
    cursor.close()
    conn.close()
    return trouvee


def enregistrer_usage(cle_id: int, api: str, code_http: int, duree_ms: int) -> None:
    """Ne doit jamais faire échouer la réponse au client : une erreur ici est ignorée."""
    try:
        conn = get_connection()
        cursor = get_cursor(conn)
        cursor.execute(
            "INSERT INTO usage_api (cle_id, api, succes, code_http, duree_ms) VALUES (%s, %s, %s, %s, %s)",
            (cle_id, api, 200 <= code_http < 300, code_http, duree_ms),
        )
        cursor.execute("UPDATE cles_api SET derniere_utilisation = NOW() WHERE id = %s", (cle_id,))
        conn.commit()
        cursor.close()
        conn.close()
    except Exception:
        pass


# --- Limite de requêtes par minute, en mémoire (suffisant pour un seul serveur) ---
_appels: dict[int, deque] = defaultdict(deque)
_verrou = threading.Lock()


def _verifier_limite(cle_id: int) -> None:
    maintenant = time.monotonic()
    with _verrou:
        file = _appels[cle_id]
        while file and maintenant - file[0] > 60:
            file.popleft()
        if len(file) >= LIMITE_PAR_MINUTE:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Trop de requêtes : {LIMITE_PAR_MINUTE} par minute au maximum.",
                headers={"Retry-After": "60"},
            )
        file.append(maintenant)


def verifier_cle_api(cle: str | None = Depends(entete_cle)) -> dict:
    """Dépendance FastAPI : refuse l'appel si la clé est absente, inconnue ou désactivée."""
    if not cle:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clé API manquante (en-tête X-API-Key).")
    conn = get_connection()
    cursor = get_cursor(conn)
    cursor.execute("SELECT id, nom, actif FROM cles_api WHERE empreinte = %s", (_empreinte(cle),))
    ligne = cursor.fetchone()
    cursor.close()
    conn.close()
    if not ligne or not ligne["actif"]:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Clé API invalide ou désactivée.")
    _verifier_limite(ligne["id"])
    return {"id": ligne["id"], "nom": ligne["nom"]}
