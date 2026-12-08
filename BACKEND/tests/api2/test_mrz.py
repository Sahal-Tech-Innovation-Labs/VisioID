from datetime import date

from app.api2.mrz import chiffre_controle, lire_mrz

# Spécimens officiels de la norme OACI 9303
PASSEPORT = (
    "P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<\n"
    "L898902C36UTO7408122F1204159ZE184226B<<<<<10"
)
CARTE = (
    "I<UTOD231458907<<<<<<<<<<<<<<<\n"
    "7408122F1204159UTO<<<<<<<<<<<6\n"
    "ERIKSSON<<ANNA<MARIA<<<<<<<<<<"
)


def test_chiffre_controle():
    assert chiffre_controle("L898902C3") == "6"
    assert chiffre_controle("740812") == "2"
    assert chiffre_controle("120415") == "9"


def test_passeport():
    mrz = lire_mrz(PASSEPORT)
    assert mrz.format == "TD3"
    assert mrz.type_document == "passeport"
    assert mrz.valide
    assert mrz.nom == "ERIKSSON"
    assert mrz.prenoms == "ANNA MARIA"
    assert mrz.numero == "L898902C3"
    assert mrz.nationalite == "UTO"
    assert mrz.date_naissance == date(1974, 8, 12)
    assert mrz.sexe == "F"
    assert mrz.date_expiration == date(2012, 4, 15)


def test_carte_identite():
    mrz = lire_mrz(CARTE)
    assert mrz.format == "TD1"
    assert mrz.type_document == "cni"
    assert mrz.valide
    assert mrz.numero == "D23145890"
    assert mrz.nom == "ERIKSSON"
    assert mrz.date_naissance == date(1974, 8, 12)


def test_corrige_les_confusions_de_l_ocr():
    # O lu à la place de 0 dans les dates, espaces parasites, texte autour de la MRZ
    texte = (
        "REPUBLIQUE D'UTOPIE\nPASSEPORT\n"
        "P<UTOERIKSSON<<ANNA<MARIA<<<<<<<<<<<<<<<<<<<\n"
        "L898902C36UTO74O8122F12O4159ZE184226B<<<<< 10\n"
    )
    mrz = lire_mrz(texte)
    assert mrz.valide
    assert mrz.date_naissance == date(1974, 8, 12)


def test_mrz_abimee_detectee():
    abimee = PASSEPORT.replace("L898902C36", "L898902C37")
    mrz = lire_mrz(abimee)
    assert not mrz.valide
    assert not mrz.controles["numero"]
    assert mrz.champs()["numero"][1] is False


def test_pas_de_mrz():
    assert lire_mrz("CARTE NATIONALE D'IDENTITE\nNom : OUEDRAOGO") is None
