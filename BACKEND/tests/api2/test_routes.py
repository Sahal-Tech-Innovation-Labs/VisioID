import io
import shutil
from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.api2 import cles, ocr, routes
from app.api2.cles import verifier_cle_api

POLICES = [
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/cour.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def _tesseract_present() -> bool:
    ocr._configurer()
    return bool(shutil.which(ocr.pytesseract.pytesseract.tesseract_cmd))


def _police():
    for chemin in POLICES:
        if Path(chemin).exists():
            return ImageFont.truetype(chemin, 34)
    return None


def _faux_passeport() -> bytes:
    """Image simple d'un passeport avec la MRZ du spécimen OACI."""
    police = _police()
    image = Image.new("RGB", (1500, 900), "white")
    dessin = ImageDraw.Draw(image)
    dessin.text((60, 60), "PASSEPORT / PASSPORT", fill="black", font=police)
    dessin.text((60, 140), "Nom / Surname : ERIKSSON", fill="black", font=police)
    dessin.text((60, 690), "P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<", fill="black", font=police)
    dessin.text((60, 760), "L898902C36UTO7408122F1204159ZE184226B<<<<<10", fill="black", font=police)
    tampon = io.BytesIO()
    image.save(tampon, format="PNG")
    return tampon.getvalue()


@pytest.fixture
def usages(monkeypatch):
    """Remplace le compteur (base de données) par une simple liste."""
    appels = []
    monkeypatch.setattr(routes, "enregistrer_usage", lambda cle_id, api, code, duree: appels.append((api, code)))
    return appels


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(routes.router)
    return app


@pytest.fixture
def client(usages):
    app = _app()
    app.dependency_overrides[verifier_cle_api] = lambda: {"id": 1, "nom": "test"}
    return TestClient(app)


def test_refuse_sans_cle():
    reponse = TestClient(_app()).post("/api2/extract", files={"recto": ("a.png", b"x", "image/png")})
    assert reponse.status_code == 401
    assert "X-API-Key" in reponse.json()["detail"]


def test_refuse_une_cle_inconnue(monkeypatch):
    class FausseBase:
        def cursor(self, **_):
            return self
        def execute(self, *_):
            pass
        def fetchone(self):
            return None
        def close(self):
            pass

    monkeypatch.setattr(cles, "get_connection", lambda: FausseBase())
    monkeypatch.setattr(cles, "get_cursor", lambda conn: conn)
    reponse = TestClient(_app()).post(
        "/api2/extract",
        headers={"X-API-Key": "cs_live_inconnue"},
        files={"recto": ("a.png", b"x", "image/png")},
    )
    assert reponse.status_code == 401


def test_limite_par_minute(monkeypatch):
    monkeypatch.setattr(cles, "LIMITE_PAR_MINUTE", 2)
    cles._appels.clear()
    cles._verifier_limite(99)
    cles._verifier_limite(99)
    with pytest.raises(HTTPException) as erreur:
        cles._verifier_limite(99)
    assert erreur.value.status_code == 429


def test_refuse_un_faux_fichier(client, usages):
    reponse = client.post("/api2/extract", files={"recto": ("a.png", b"pas une image", "image/png")})
    assert reponse.status_code == 400
    assert usages == [("api2", 400)]


def test_transmet_le_verso(client, monkeypatch):
    recus = {}

    def faux_extraire(recto, verso=None):
        recus["recto"], recus["verso"] = recto, verso
        raise routes.ExtractionImpossible("test")

    monkeypatch.setattr(routes, "extraire", faux_extraire)
    client.post("/api2/extract", files={"recto": ("r.png", b"R"), "verso": ("v.png", b"V")})
    assert recus == {"recto": b"R", "verso": b"V"}

    # Verso vide (Swagger, navigateurs) : accepté et ignoré
    reponse = client.post("/api2/extract", files={"recto": ("r.png", b"R")}, data={"verso": ""})
    assert reponse.status_code == 422 and reponse.json()["detail"] == "test"
    assert recus["verso"] is None


@pytest.mark.skipif(not _tesseract_present() or _police() is None, reason="Tesseract ou police absents")
def test_lit_un_passeport(client, usages):
    reponse = client.post("/api2/extract", files={"recto": ("passeport.png", _faux_passeport(), "image/png")})
    assert reponse.status_code == 200
    resultat = reponse.json()

    assert resultat["type_document"] == "passeport"
    assert resultat["mrz_valide"] is True
    champs = resultat["champs"]
    assert champs["numero"] == {"valeur": "L898902C3", "source": "mrz", "a_verifier": False}
    assert champs["nom"]["valeur"] == "ERIKSSON"
    assert champs["date_naissance"]["valeur"] == "1974-08-12"
    assert "Le document est expiré." in resultat["alertes"]
    assert usages == [("api2", 200)]
