"""
Crée une clé API pour une solution cliente de l'API 2.

Usage (dans le dossier BACKEND, ou dans le Shell de Render) :
    python scripts/creer_cle_api.py "Nom de la solution"

La clé s'affiche une seule fois : copiez-la et transmettez-la au client par un canal sûr.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from app.api2.cles import creer_cle, init_tables_cles  # noqa: E402


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        print('Usage : python scripts/creer_cle_api.py "Nom de la solution"')
        sys.exit(1)
    init_tables_cles()
    cle = creer_cle(sys.argv[1].strip())
    print("Clé créée pour :", cle["nom"], f"(id {cle['id']})")
    print("Clé API (affichée une seule fois) :", cle["cle"])


if __name__ == "__main__":
    main()
