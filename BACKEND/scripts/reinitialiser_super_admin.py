"""
Change le mot de passe du compte super admin quand il a été oublié.

Usage (dans le dossier BACKEND) :
    python scripts/reinitialiser_super_admin.py            base du fichier .env (ou de Render, dans son Shell)
    python scripts/reinitialiser_super_admin.py --en-ligne  demande l'adresse de la base en ligne

Le mot de passe et l'adresse de la base sont tapés à l'écran sans s'afficher.
Ils ne sont ni écrits dans un fichier, ni gardés dans l'historique du terminal.
"""

import os
import sys
from getpass import getpass
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    if sys.argv[1:] not in ([], ["--en-ligne"]):
        print(__doc__)
        return 1

    if sys.argv[1:] == ["--en-ligne"]:
        url = getpass("Adresse de la base en ligne (External Database URL, invisible) : ").strip()
        if not url.startswith(("postgres://", "postgresql://")):
            print("Adresse invalide : elle doit commencer par postgresql://")
            return 1
        os.environ["DATABASE_URL"] = url

    # Importé après, pour que l'adresse saisie soit prise en compte
    from app.models.database import DATABASE_URL, get_connection, get_cursor, pwd_context

    hote = urlparse(DATABASE_URL or "").hostname
    print("Base utilisée :", "LOCALE (ce PC)" if hote in ("localhost", "127.0.0.1") else "EN LIGNE")

    conn = get_connection()
    try:
        cursor = get_cursor(conn)
        cursor.execute("SELECT id, login FROM users WHERE role = 'super_admin' ORDER BY id")
        comptes = {u["login"]: u["id"] for u in cursor.fetchall()}
        if not comptes:
            print("Aucun compte super admin dans cette base.")
            return 1
        print("Login super admin :", ", ".join(comptes))

        login = next(iter(comptes))
        if len(comptes) > 1:
            login = input("Lequel changer ? ").strip()
            if login not in comptes:
                print("Ce login n'existe pas dans la liste.")
                return 1

        nouveau = getpass("Nouveau mot de passe (invisible, 8 caractères minimum) : ")
        if len(nouveau) < 8 or len(nouveau.encode("utf-8")) > 72:
            print("Le mot de passe doit faire entre 8 et 72 caractères. Rien n'a été changé.")
            return 1
        if getpass("Tapez-le encore une fois : ") != nouveau:
            print("Les deux mots de passe sont différents. Rien n'a été changé.")
            return 1

        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (pwd_context.hash(nouveau), comptes[login]),
        )
        conn.commit()
    finally:
        conn.close()

    print(f"C'est fait. Connectez-vous avec le login « {login} » et le nouveau mot de passe.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
