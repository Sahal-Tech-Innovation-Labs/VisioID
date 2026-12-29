"""Emails (sans rien envoyer) et acceptation des conditions à l'inscription."""
import httpx
import pytest
from fastapi import BackgroundTasks, HTTPException

from app.routers import entreprises
from app.services import email_service as es

INSCRIPTION = dict(nom_entreprise="Hôtel Test", secteur="hotel", nom="Test", prenom="Awa",
                   email="awa@example.com", login="awa.test", password="motdepasse")


def test_inscription_refusee_sans_acceptation(monkeypatch):
    monkeypatch.setattr(entreprises, "get_connection", lambda: pytest.fail("base appelée"))
    with pytest.raises(HTTPException) as e:
        entreprises.register(entreprises.InscriptionSchema(**INSCRIPTION), BackgroundTasks())
    assert e.value.status_code == 400
    assert "conditions" in e.value.detail


def test_brevo_utilise_quand_la_cle_existe(monkeypatch):
    appels = []

    def faux_post(url, **kw):
        appels.append((url, kw))
        return httpx.Response(201, request=httpx.Request("POST", url))

    monkeypatch.setattr(es, "BREVO_API_KEY", "cle-factice")
    monkeypatch.setattr(es.httpx, "post", faux_post)
    monkeypatch.setattr(es, "FRONTEND_URL", "https://exemple.test")
    es.envoyer_email_verification("awa@example.com", "Awa", "jeton123")

    url, kw = appels[0]
    assert url == es.BREVO_URL
    assert kw["headers"]["api-key"] == "cle-factice"
    assert kw["json"]["to"] == [{"email": "awa@example.com"}]
    assert "https://exemple.test/verify-email?token=jeton123" in kw["json"]["textContent"]


def test_erreur_brevo_signalee(monkeypatch):
    monkeypatch.setattr(es, "BREVO_API_KEY", "cle-factice")
    monkeypatch.setattr(es.httpx, "post", lambda url, **kw: httpx.Response(401, request=httpx.Request("POST", url)))
    with pytest.raises(httpx.HTTPStatusError):
        es.envoyer_email_compte_valide("awa@example.com", "Hôtel Test")


@pytest.mark.parametrize("port,classe,tls", [(587, "SMTP", True), (465, "SMTP_SSL", False)])
def test_smtp_selon_le_port(monkeypatch, port, classe, tls):
    actions = []

    class FauxSMTP:
        def __init__(self, *a, **k): actions.append("connexion")
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self): actions.append("tls")
        def login(self, *a): actions.append("login")
        def sendmail(self, *a): actions.append("envoi")

    for nom, valeur in dict(BREVO_API_KEY=None, SMTP_HOST="smtp.test", SMTP_PORT=port,
                            SMTP_USER="u", SMTP_PASSWORD="p").items():
        monkeypatch.setattr(es, nom, valeur)
    monkeypatch.setattr(es.smtplib, classe, FauxSMTP)
    es.envoyer_email_verification("awa@example.com", "Awa", "jeton")
    assert ("tls" in actions) == tls
    assert actions[-2:] == ["login", "envoi"]


def test_texte_saisi_echappe_dans_le_html():
    html = es._gabarit("T", ["<script>x</script>"], "B", 'https://a.test/?a="b')
    assert "<script>" not in html
    assert '"b"' not in html
