import os
import platform
import shutil
from functools import lru_cache

import numpy as np
import pytesseract

from app.api2.config import get_parametres

CARACTERES_MRZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"
CHEMIN_WINDOWS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


@lru_cache
def _configurer() -> None:
    chemin = get_parametres().tesseract_cmd or shutil.which("tesseract")
    if not chemin and platform.system() == "Windows" and os.path.exists(CHEMIN_WINDOWS):
        chemin = CHEMIN_WINDOWS
    if chemin:
        pytesseract.pytesseract.tesseract_cmd = chemin


@lru_cache
def _langue_mrz() -> str:
    # La police OCR-B (celle de la MRZ) est bien mieux lue avec son modèle dédié, s'il est installé
    _configurer()
    return "ocrb" if "ocrb" in pytesseract.get_languages() else "eng"


def lire_texte(image: np.ndarray) -> str:
    _configurer()
    return pytesseract.image_to_string(image, lang="fra+eng", config="--psm 3", timeout=30)


def lire_mrz(image: np.ndarray) -> str:
    config = f"--psm 6 -c tessedit_char_whitelist={CARACTERES_MRZ}"
    return pytesseract.image_to_string(image, lang=_langue_mrz(), config=config, timeout=15)
