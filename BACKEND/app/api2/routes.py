"""
API 2 : extraction de pièces d'identité pour les solutions clientes (moteur venu de Zind Naaba).

- Accès par clé API (en-tête X-API-Key), indépendant des comptes CniScan.
- Rien n'est enregistré : les fichiers restent en mémoire et sont oubliés après la réponse.
- Seul un compteur sans donnée personnelle est tenu (clé, réussite, durée).
L'API 1 (routes /extract de CniScan) n'est pas touchée.
"""

import logging
import time

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field
from starlette.datastructures import UploadFile as FichierRecu

from app.api2.cles import changer_statut_cle, creer_cle, enregistrer_usage, lister_cles, verifier_cle_api
from app.api2.extraction import ExtractionImpossible, extraire
from app.api2.pretraitement import TAILLE_MAX, ImageInvalide
from app.api2.schemas import ResultatExtraction
from app.routers.auth import require_super_admin

journal = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api2", tags=["API 2 - Extraction"])
router_admin = APIRouter(prefix="/admin/cles-api", tags=["API 2 - Clés API (super admin)"])


def _lire(fichier: UploadFile) -> bytes:
    contenu = fichier.file.read(TAILLE_MAX + 1)
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Fichier trop lourd (10 Mo maximum).")
    return contenu


@router.post(
    "/extract",
    response_model=ResultatExtraction,
    summary="Lire une pièce d'identité",
    responses={
        400: {"description": "Fichier qui n'est pas une image JPEG/PNG ou un PDF valide"},
        401: {"description": "Clé API manquante, invalide ou désactivée"},
        413: {"description": "Fichier trop lourd (10 Mo maximum)"},
        422: {"description": "Document illisible : reprendre une photo plus nette"},
        429: {"description": "Trop de requêtes par minute"},
    },
)
def extraire_piece(
    recto: UploadFile = File(..., description="Recto de la pièce : JPEG, PNG ou PDF (2 pages max)"),
    # Swagger et certains navigateurs envoient "" quand aucun verso n'est choisi
    verso: UploadFile | str | None = File(default=None, description="Verso (facultatif, conseillé pour les CNI)"),
    client: dict = Depends(verifier_cle_api),
):
    """
    Lit une CNI, un passeport ou un titre de séjour et renvoie les champs trouvés.
    Pour chaque champ : sa valeur, sa source (mrz, ia ou regles) et s'il faut le vérifier.
    Aucune donnée n'est conservée par CniScan.
    """
    debut = time.monotonic()
    code = 200
    try:
        # Selon la version de FastAPI, le fichier reçu est un UploadFile de FastAPI ou de Starlette :
        # on teste la classe de Starlette, qui couvre les deux.
        contenu_verso = _lire(verso) if isinstance(verso, FichierRecu) else b""
        return extraire(_lire(recto), contenu_verso or None)
    except HTTPException as erreur:
        code = erreur.status_code
        raise
    except ImageInvalide as erreur:
        code = 400
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(erreur))
    except ExtractionImpossible as erreur:
        code = 422
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(erreur))
    except Exception as erreur:
        code = 500
        # Pas de contenu dans le journal : il pourrait contenir des données de la pièce
        journal.error("API 2 : erreur inattendue (%s)", type(erreur).__name__)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Erreur interne pendant la lecture. Réessayez.")
    finally:
        duree_ms = int((time.monotonic() - debut) * 1000)
        enregistrer_usage(client["id"], "api2", code, duree_ms)
        journal.info("API 2 : client=%s, code=%s, durée=%s ms", client["nom"], code, duree_ms)


# --- Gestion des clés (réservée au super admin de CniScan) ---

class NouvelleCle(BaseModel):
    nom: str = Field(min_length=1, max_length=100, description="Nom de la solution cliente")


class StatutCle(BaseModel):
    actif: bool


@router_admin.post("")
def creer_une_cle(donnees: NouvelleCle, _: dict = Depends(require_super_admin)):
    """Crée une clé. Elle n'est affichée qu'une seule fois : la copier tout de suite."""
    cle = creer_cle(donnees.nom.strip())
    return {
        "success": True,
        "message": "Copiez cette clé maintenant : elle ne sera plus jamais affichée.",
        "data": cle,
    }


@router_admin.get("")
def lister_les_cles(_: dict = Depends(require_super_admin)):
    """Liste des clés (sans la clé elle-même) avec le nombre d'appels."""
    return {"success": True, "data": lister_cles()}


@router_admin.put("/{cle_id}/statut")
def changer_statut(cle_id: int, donnees: StatutCle, _: dict = Depends(require_super_admin)):
    """Désactive (actif=false) ou réactive (actif=true) une clé."""
    if not changer_statut_cle(cle_id, donnees.actif):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Clé introuvable.")
    return {"success": True, "message": "Clé activée." if donnees.actif else "Clé désactivée."}
