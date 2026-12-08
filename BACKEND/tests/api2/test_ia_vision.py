from types import SimpleNamespace

import pytest

from app.api2 import extraction
from tests.api2.test_routes import _faux_passeport, _police, _tesseract_present


def test_regles_jamais_sur_une_carte_etrangere():
    assert extraction._est_burkinabe(SimpleNamespace(pays_emission="BFA"), "") is True
    assert extraction._est_burkinabe(SimpleNamespace(pays_emission="BEN"), "BURKINA") is False
    assert extraction._est_burkinabe(None, "REPUBLIQUE DU BENIN") is False
    assert extraction._est_burkinabe(None, "Burkina Faso") is True


@pytest.mark.skipif(not _tesseract_present() or _police() is None, reason="Tesseract ou police absents")
def test_mrz_controle_la_lecture_de_l_ia(monkeypatch):
    lecture_ia = {
        "type_document": "passeport", "nom": "ERIKSSON", "prenoms": "ANNA MARIA",
        "numero": "L898902C8",  # erreur de l'IA : la MRZ doit l'emporter
        "date_naissance": "1974-08-12", "lieu_naissance": "ZENITH", "date_delivrance": "2002-04-16",
    }
    monkeypatch.setattr(extraction, "extraire_avec_ia", lambda images: lecture_ia)

    resultat = extraction.extraire(_faux_passeport())
    champs = resultat.champs

    assert champs.numero.valeur == "L898902C3" and champs.numero.source == "mrz"
    assert champs.date_naissance.a_verifier is False  # MRZ et IA d'accord
    assert champs.lieu_naissance.valeur == "ZENITH" and champs.lieu_naissance.source == "ia"
    assert champs.date_delivrance.valeur == "2002-04-16"
