"""
Lecture principale : Groq vision lit directement les images de la pièce (comme CNIScan).
Les images envoyées sont celles déjà préparées : niveaux de gris, 1600 px de large, sans métadonnées EXIF.
Désactivable avec IA_ACTIVEE=false (on retombe alors sur la MRZ et les règles).
"""

import base64
import json
import logging
from functools import lru_cache

import cv2
import numpy as np
from groq import Groq

from app.api2.config import get_parametres

journal = logging.getLogger(__name__)

CHAMPS_ATTENDUS = (
    "type_document", "pays_emission", "nom", "prenoms", "numero", "nationalite",
    "date_naissance", "lieu_naissance", "sexe", "profession", "date_delivrance", "date_expiration",
)

CONSIGNE = """Tu lis une pièce d'identité (carte d'identité, passeport ou titre de séjour) de n'importe quel pays.
Tu reçois une ou deux images : le recto, puis le verso s'il existe.
Réponds uniquement avec un objet JSON contenant exactement ces clés :
- "type_document" : "cni", "passeport", "carte_sejour" ou "autre"
- "pays_emission" : pays qui a délivré la pièce, code ISO 3166 alpha-3 (ex. BFA, BEN, CIV, FRA)
- "nom" : nom de famille seulement
- "prenoms" : prénom(s) seulement
- "numero" : numéro du document, sans espaces. Ne pas confondre avec le code pays
- "nationalite" : code ISO 3166 alpha-3
- "date_naissance" : format AAAA-MM-JJ
- "lieu_naissance" : lieu de naissance tel qu'écrit, sans le code pays
- "sexe" : "M" ou "F"
- "profession"
- "date_delivrance" : format AAAA-MM-JJ
- "date_expiration" : format AAAA-MM-JJ
Si une information est absente ou illisible, mets null. N'invente jamais une valeur."""


@lru_cache
def _client() -> Groq:
    return Groq(api_key=get_parametres().groq_api_key, timeout=30, max_retries=1)


def ia_disponible() -> bool:
    parametres = get_parametres()
    return parametres.ia_activee and bool(parametres.groq_api_key)


def _en_url(image: np.ndarray) -> str:
    ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise ValueError("encodage impossible")
    return "data:image/jpeg;base64," + base64.b64encode(jpeg.tobytes()).decode()


def extraire_avec_ia(images: list[np.ndarray]) -> dict | None:
    if not ia_disponible() or not images:
        return None
    contenu = [{"type": "text", "text": "Lis cette pièce d'identité."}]
    contenu += [{"type": "image_url", "image_url": {"url": _en_url(image)}} for image in images]
    try:
        reponse = _client().chat.completions.create(
            model=get_parametres().groq_modele_vision,
            messages=[
                {"role": "system", "content": CONSIGNE},
                {"role": "user", "content": contenu},
            ],
            response_format={"type": "json_object"},
            temperature=0,
        )
        donnees = json.loads(reponse.choices[0].message.content)
    except Exception as erreur:
        # Pas de contenu dans le journal : il pourrait contenir des données de la pièce
        journal.warning("Lecture par IA impossible : %s", type(erreur).__name__)
        return None

    if not isinstance(donnees, dict):
        return None
    return {cle: donnees.get(cle) for cle in CHAMPS_ATTENDUS}
