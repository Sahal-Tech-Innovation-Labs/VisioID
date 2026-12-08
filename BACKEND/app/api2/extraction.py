"""
Extraction hybride d'une pièce d'identité :
1. la MRZ, vérifiée par ses chiffres de contrôle (sert de contrôle) ;
2. Groq vision, qui lit directement l'image, pour tous les pays ;
3. secours sans IA : règles de la CNI burkinabè (jamais sur une carte étrangère).
Quand deux sources donnent la même valeur, le champ est confirmé ; sinon il est marqué à vérifier.
"""

import logging
import re
import unicodedata
from datetime import date

import numpy as np

from app.api2 import ocr
from app.api2.ia import extraire_avec_ia
from app.api2.mrz import CHAMPS_AVEC_CONTROLE, ResultatMRZ, lire_mrz
from app.api2.pretraitement import binariser, charger_pages, preparer_pour_ocr, zones_mrz
from app.api2.regles_cni import detecter_type, extraire_regles_cni, regles_fiables
from app.api2.schemas import ChampExtrait, ChampsExtraits, ResultatExtraction

journal = logging.getLogger(__name__)

CHAMPS = tuple(ChampsExtraits.model_fields)
CHAMPS_DATES = ("date_naissance", "date_delivrance", "date_expiration")
CHAMPS_PAYS = ("nationalite", "pays_emission")
CODES_MRZ = ("nationalite", "pays_emission", "sexe")
# Champs nécessaires à la fiche de police : s'il en manque un, la réception doit le saisir
CHAMPS_ESSENTIELS = (
    "nom", "prenoms", "numero", "nationalite", "date_naissance", "lieu_naissance", "date_expiration",
)


class ExtractionImpossible(Exception):
    pass


def extraire(recto: bytes, verso: bytes | None = None) -> ResultatExtraction:
    # Chaque fichier peut être une image ou un PDF (jusqu'à 2 pages) : on met toutes les pages à la suite
    images = charger_pages(recto)
    if verso:
        images += charger_pages(verso)

    # 1. La MRZ : ses chiffres de contrôle servent à vérifier ce que lit l'IA
    mrz = _chercher_mrz(images)
    champs: dict[str, ChampExtrait] = {}
    if mrz:
        for nom, (valeur, fiable) in mrz.champs().items():
            _ajouter(champs, nom, valeur, "mrz", a_verifier=not fiable)
    type_document = mrz.type_document if mrz else None

    # 2. Groq vision lit l'image : source principale pour tous les pays
    resultat_ia = extraire_avec_ia(images)
    source_ia = resultat_ia is not None
    if resultat_ia:
        type_document = type_document or resultat_ia.get("type_document")
        for nom in CHAMPS:
            _ajouter(champs, nom, resultat_ia.get(nom), "ia", a_verifier=True)
    else:
        # 3. Secours si l'IA est coupée ou en panne : OCR + règles de la CNI burkinabè
        texte = "\n".join(ocr.lire_texte(preparer_pour_ocr(image)) for image in images)
        if mrz is None and not texte.strip():
            raise ExtractionImpossible("Aucun texte lisible sur le document. Reprenez une photo plus nette.")
        type_document = type_document or detecter_type(texte)
        if type_document in ("cni", None) and _est_burkinabe(mrz, texte):
            regles = extraire_regles_cni(texte)
            if mrz or regles_fiables(regles):
                type_document = type_document or "cni"
                for nom, valeur in regles.items():
                    _ajouter(champs, nom, valeur, "regles", a_verifier=True)

    if not champs:
        raise ExtractionImpossible("Le document n'a pas pu être lu. Reprenez une photo plus nette.")

    journal.info(
        "Extraction : type=%s, mrz=%s, mrz_valide=%s, ia=%s",
        type_document, mrz.format if mrz else None, bool(mrz and mrz.valide), source_ia,
    )

    return ResultatExtraction(
        type_document=type_document if type_document in ("cni", "passeport", "carte_sejour", "autre") else None,
        champs=ChampsExtraits(**champs),
        mrz_lue=mrz is not None,
        mrz_valide=bool(mrz and mrz.valide),
        alertes=_alertes(champs, mrz, type_document, verso is not None),
    )


def _est_burkinabe(mrz: ResultatMRZ | None, texte: str) -> bool:
    """Les règles écrivent « BFA » : on ne les applique jamais à une carte d'un autre pays."""
    if mrz:
        return mrz.pays_emission == "BFA"
    return "BURKINA" in texte.upper()


def _chercher_mrz(images: list[np.ndarray]) -> ResultatMRZ | None:
    """Le verso d'abord (MRZ des cartes d'identité), puis le recto (passeport). S'arrête dès qu'une MRZ est valide."""
    meilleure = None
    for image in reversed(images):
        for zone in zones_mrz(image):
            resultat = lire_mrz(ocr.lire_mrz(binariser(zone)))
            if resultat is None:
                continue
            if resultat.valide:
                return resultat
            if meilleure is None or sum(resultat.controles.values()) > sum(meilleure.controles.values()):
                meilleure = resultat
    return meilleure


def _ajouter(champs: dict[str, ChampExtrait], nom: str, valeur, source: str, a_verifier: bool) -> None:
    valeur = _normaliser(nom, valeur)
    if not valeur:
        return

    actuel = champs.get(nom)
    if actuel is None:
        champs[nom] = ChampExtrait(valeur=valeur, source=source, a_verifier=a_verifier)
    elif actuel.a_verifier and not a_verifier:
        champs[nom] = ChampExtrait(valeur=valeur, source=source, a_verifier=False)
    elif _identiques(actuel.valeur, valeur):
        # Deux sources indépendantes donnent la même chose : le champ est confirmé
        actuel.a_verifier = False
    elif actuel.source == "mrz" and not actuel.a_verifier and (nom in CHAMPS_AVEC_CONTROLE or nom in CODES_MRZ):
        # Chiffre de contrôle ou code court de la MRZ : elle l'emporte
        pass
    elif actuel.source == "mrz" and source == "ia" and nom in ("nom", "prenoms"):
        # Les noms de la MRZ n'ont pas de chiffre de contrôle : l'IA lit souvent mieux, la réception vérifie
        champs[nom] = ChampExtrait(valeur=valeur, source=source, a_verifier=True)
    else:
        actuel.a_verifier = True


def _normaliser(nom: str, valeur) -> str | None:
    if valeur is None:
        return None
    if isinstance(valeur, date):
        return valeur.isoformat()
    valeur = " ".join(str(valeur).split())
    if not valeur:
        return None
    if nom in CHAMPS_DATES:
        return _date_iso(valeur)
    if nom in CHAMPS_PAYS:
        valeur = valeur.upper()
        return valeur if re.fullmatch(r"[A-Z]{1,3}", valeur) else None
    if nom == "sexe":
        valeur = valeur[:1].upper()
        return valeur if valeur in ("M", "F") else None
    if nom == "numero":
        return re.sub(r"[\s<]", "", valeur).upper() or None
    if nom in ("nom", "prenoms"):
        return valeur.upper()
    return valeur


def _date_iso(valeur: str) -> str | None:
    iso = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", valeur)
    francaise = re.search(r"(\d{1,2})[/.\-\s](\d{1,2})[/.\-\s](\d{4})", valeur)
    try:
        if iso:
            return date(int(iso[1]), int(iso[2]), int(iso[3])).isoformat()
        if francaise:
            return date(int(francaise[3]), int(francaise[2]), int(francaise[1])).isoformat()
    except ValueError:
        return None
    return None


def _identiques(a: str, b: str) -> bool:
    def simplifier(texte: str) -> str:
        sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
        return re.sub(r"[^A-Z0-9]", "", sans_accents.upper())

    return simplifier(a) == simplifier(b)


def _alertes(champs: dict[str, ChampExtrait], mrz: ResultatMRZ | None, type_document, avec_verso: bool) -> list[str]:
    alertes = []
    if mrz and not mrz.valide:
        alertes.append("La bande MRZ est mal lue : vérifiez les champs signalés.")
    if mrz is None and type_document == "passeport":
        alertes.append("Bande MRZ du passeport introuvable : une photo plus nette améliorerait la lecture.")
    if mrz is None and type_document == "cni" and not avec_verso:
        alertes.append("Ajoutez le verso de la carte pour une lecture plus fiable.")

    expiration = champs.get("date_expiration")
    if expiration and expiration.valeur < date.today().isoformat():
        alertes.append("Le document est expiré.")

    manquants = [nom for nom in CHAMPS_ESSENTIELS if nom not in champs]
    if manquants:
        alertes.append("Champs non lus, à saisir : " + ", ".join(manquants) + ".")
    return alertes
