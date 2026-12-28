"""
Durée de conservation des extractions.

Chaque structure choisit sa durée (90 jours par défaut). Si EFFACEMENT_AUTOMATIQUE=true,
une tâche tourne une fois par jour et efface les extractions plus anciennes que cette durée.
Sans cette variable, rien n'est jamais effacé.
"""

import asyncio
import logging
import os

from app.models.database import get_connection, get_cursor, set_tenant_context

_log = logging.getLogger("conservation")

EFFACEMENT_AUTOMATIQUE = os.getenv("EFFACEMENT_AUTOMATIQUE", "false").strip().lower() == "true"

DUREE_PAR_DEFAUT = 90
DUREES_AUTORISEES = (30, 90, 180, 365)

INTERVALLE_SECONDES = 24 * 60 * 60   # une fois par jour
PREMIER_PASSAGE_SECONDES = 60        # laisse le serveur démarrer avant le premier passage


def purger_extractions() -> int:
    """Efface les extractions plus anciennes que la durée de leur structure. Renvoie le nombre effacé."""
    conn = get_connection()
    try:
        # La table est protégée par RLS : la purge agit pour toutes les structures
        set_tenant_context(conn, "", "super_admin")
        cursor = get_cursor(conn)
        # date_enreg est un texte « AAAA-MM-JJ ... » : on ignore les valeurs mal formées
        cursor.execute(r"""
            DELETE FROM extractions e
            USING entreprises en
            WHERE e.entreprise_id = en.id
              AND e.date_enreg ~ '^\d{4}-\d{2}-\d{2}'
              AND LEFT(e.date_enreg, 10)::date
                  < (NOW() AT TIME ZONE 'Africa/Abidjan')::date - en.duree_conservation_jours
        """)
        nombre = cursor.rowcount
        conn.commit()
        cursor.close()
    finally:
        conn.close()
    _log.info("Purge des extractions : %s effacée(s)", nombre)
    return nombre


async def boucle_purge():
    """Lance la purge au démarrage puis une fois par jour. Une panne ne l'arrête jamais."""
    await asyncio.sleep(PREMIER_PASSAGE_SECONDES)
    while True:
        try:
            await asyncio.to_thread(purger_extractions)
        except Exception:
            _log.exception("Échec de la purge des extractions")
        await asyncio.sleep(INTERVALLE_SECONDES)
