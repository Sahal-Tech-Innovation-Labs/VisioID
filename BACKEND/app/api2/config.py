"""
Réglages du moteur de l'API 2, lus dans les variables d'environnement (Render ou .env).
Remplace le fichier de configuration du projet Zind Naaba, d'où vient ce moteur.
"""

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Parametres:
    tesseract_cmd: str | None
    ia_activee: bool
    groq_api_key: str | None
    groq_modele_vision: str


@lru_cache
def get_parametres() -> Parametres:
    return Parametres(
        tesseract_cmd=os.getenv("TESSERACT_CMD") or None,
        ia_activee=os.getenv("API2_IA_ACTIVEE", "true").strip().lower() not in ("false", "0", "non", "no"),
        groq_api_key=os.getenv("GROQ_API_KEY") or None,
        groq_modele_vision=os.getenv("GROQ_MODELE_VISION", "qwen/qwen3.8-27b"),
    )
