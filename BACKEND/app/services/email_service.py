"""
Envoi des emails de CNIScan.

Deux façons d'envoyer, choisies par les variables d'environnement :
- BREVO_API_KEY renseignée : API HTTPS de Brevo (marche aussi sur un serveur
  Render gratuit, où les ports SMTP sont bloqués) ;
- sinon SMTP_HOST, SMTP_USER et SMTP_PASSWORD : SMTP classique ;
- sinon : mode secours, le message est affiché dans le terminal.
"""
from dotenv import load_dotenv
load_dotenv()
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from html import escape

import httpx

BREVO_API_KEY = os.getenv("BREVO_API_KEY")
BREVO_URL = "https://api.brevo.com/v3/smtp/email"

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT") or "587")
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

# Adresse qui apparaît comme expéditeur
SMTP_FROM = os.getenv("SMTP_FROM") or SMTP_USER or "no-reply@cniscan.local"
EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME") or "CNIScan"

# Adresse de Sahal prévenue quand une entreprise attend sa validation (facultatif)
PLATEFORME_EMAIL = os.getenv("PLATEFORME_EMAIL")

FRONTEND_URL = (os.getenv("FRONTEND_URL") or "http://localhost:3000").rstrip("/")
DELAI_ENVOI = 15  # secondes


def _envoyer(destinataire: str, sujet: str, texte: str, html: str):
    if BREVO_API_KEY:
        reponse = httpx.post(
            BREVO_URL,
            headers={"api-key": BREVO_API_KEY, "accept": "application/json"},
            json={
                "sender": {"name": EMAIL_FROM_NAME, "email": SMTP_FROM},
                "to": [{"email": destinataire}],
                "subject": sujet,
                "textContent": texte,
                "htmlContent": html,
            },
            timeout=DELAI_ENVOI,
        )
        reponse.raise_for_status()
        return

    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD:
        print("=" * 60)
        print("[EMAIL - mode secours, envoi non configuré]")
        print(f"Destinataire : {destinataire}")
        print(f"Sujet : {sujet}")
        print(texte)
        print("=" * 60)
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = sujet
    msg["From"] = formataddr((EMAIL_FROM_NAME, SMTP_FROM))
    msg["To"] = destinataire
    msg.attach(MIMEText(texte, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))

    if SMTP_PORT == 465:
        serveur = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=DELAI_ENVOI)
    else:
        serveur = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=DELAI_ENVOI)
    with serveur as server:
        if SMTP_PORT != 465:
            server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, destinataire, msg.as_string())


def _gabarit(titre: str, paragraphes: list[str], bouton: str, lien: str, note: str = "") -> str:
    """Mise en page commune. Les textes saisis par l'utilisateur sont toujours échappés."""
    corps = "".join(
        f'<p style="margin:0 0 14px;font-size:15px;line-height:1.5;color:#374151">{escape(p)}</p>'
        for p in paragraphes
    )
    bas = f'<p style="margin:18px 0 0;font-size:12px;line-height:1.5;color:#6b7280">{escape(note)}</p>' if note else ""
    lien = escape(lien, quote=True)
    return f"""<!DOCTYPE html>
<html lang="fr"><body style="margin:0;padding:24px;background:#f3f4f6;font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#ffffff;border-radius:12px;overflow:hidden">
<tr><td style="background:#0f1e3d;padding:18px 28px;color:#ffffff;font-size:18px;font-weight:bold">CNIScan</td></tr>
<tr><td style="padding:28px">
<h1 style="margin:0 0 16px;font-size:19px;color:#0f1e3d">{escape(titre)}</h1>
{corps}
<p style="margin:22px 0"><a href="{lien}" style="display:inline-block;padding:12px 22px;background:#1d4ed8;color:#ffffff;text-decoration:none;border-radius:8px;font-weight:bold;font-size:15px">{escape(bouton)}</a></p>
<p style="margin:0;font-size:12px;line-height:1.5;color:#6b7280">Si le bouton ne marche pas, copiez ce lien dans votre navigateur :<br>{lien}</p>
{bas}
</td></tr>
<tr><td style="padding:14px 28px;background:#f9fafb;font-size:12px;color:#6b7280">Sahal Tech Innovation Labs</td></tr>
</table></td></tr></table></body></html>"""


def envoyer_email_verification(destinataire: str, prenom: str, token: str):
    lien = f"{FRONTEND_URL}/verify-email?token={token}"
    note = "Si vous n'êtes pas à l'origine de cette inscription, ignorez cet email."
    texte = f"""Bonjour {prenom},

Merci de vous être inscrit sur CNIScan.

Cliquez sur ce lien pour confirmer votre adresse email (valable 24 h) :
{lien}

{note}
"""
    html = _gabarit(
        "Confirmez votre adresse email",
        [f"Bonjour {prenom},", "Merci de vous être inscrit sur CNIScan. "
         "Cliquez sur le bouton pour confirmer votre adresse email. Le lien est valable 24 heures."],
        "Confirmer mon adresse", lien, note,
    )
    _envoyer(destinataire, "Confirmez votre compte CNIScan", texte, html)


def envoyer_email_compte_valide(destinataire: str, nom_entreprise: str):
    lien = f"{FRONTEND_URL}/login"
    texte = f"""Bonjour,

Le compte de « {nom_entreprise} » a été validé. Vous pouvez maintenant vous connecter :
{lien}
"""
    html = _gabarit(
        "Votre compte est validé",
        ["Bonjour,", f"Le compte de « {nom_entreprise} » a été validé. Vous pouvez maintenant vous connecter à CNIScan."],
        "Se connecter", lien,
    )
    _envoyer(destinataire, "Votre compte CNIScan est validé", texte, html)


def envoyer_email_demande_validation(nom_entreprise: str):
    """Prévient Sahal qu'une entreprise attend sa validation. Sans adresse configurée, ne fait rien."""
    if not PLATEFORME_EMAIL:
        return
    lien = f"{FRONTEND_URL}/admin/entreprises"
    texte = f"""Bonjour,

L'entreprise « {nom_entreprise} » a confirmé son adresse email et attend votre validation :
{lien}
"""
    html = _gabarit(
        "Une entreprise attend votre validation",
        ["Bonjour,", f"L'entreprise « {nom_entreprise} » a confirmé son adresse email et attend votre validation."],
        "Voir la demande", lien,
    )
    _envoyer(PLATEFORME_EMAIL, "CNIScan : une entreprise à valider", texte, html)
