"""
Lecture de la MRZ : la bande codée en bas des passeports et au dos des cartes d'identité récentes.
Norme OACI 9303 : TD3 (passeport, 2 lignes de 44), TD2 (2 lignes de 36), TD1 (carte, 3 lignes de 30).
"""

import re
from dataclasses import dataclass, field
from datetime import date

POIDS = (7, 3, 1)

# Confusions classiques de l'OCR, à corriger selon que la position attend un chiffre ou une lettre
VERS_CHIFFRE = str.maketrans("OQDILZSGB", "000112568")
VERS_LETTRE = str.maketrans("012568", "OIZSGB")

FORMATS = (("TD3", 2, 44), ("TD2", 2, 36), ("TD1", 3, 30))
CHAMPS_AVEC_CONTROLE = ("numero", "date_naissance", "date_expiration")


@dataclass
class ResultatMRZ:
    format: str
    code_document: str
    pays_emission: str
    nom: str
    prenoms: str
    numero: str
    nationalite: str
    date_naissance: date | None
    sexe: str | None
    date_expiration: date | None
    controles: dict[str, bool] = field(default_factory=dict)

    @property
    def valide(self) -> bool:
        return all(self.controles.values())

    @property
    def type_document(self) -> str:
        code = self.code_document
        if code.startswith("P"):
            return "passeport"
        if code[1:2] == "R":
            return "carte_sejour"
        if code[:1] in ("I", "A", "C"):
            return "cni"
        return "autre"

    def champs(self) -> dict[str, tuple[object, bool]]:
        """Chaque champ avec un indicateur : fiable (vérifié par la MRZ) ou non."""
        fiable = {
            "numero": self.controles.get("numero", False),
            "date_naissance": self.controles.get("date_naissance", False) and self.date_naissance is not None,
            "date_expiration": self.controles.get("date_expiration", False) and self.date_expiration is not None,
        }
        # Les autres champs n'ont pas de chiffre de contrôle propre : on les croit si toute la MRZ est valide
        for nom in ("nom", "prenoms", "nationalite", "pays_emission", "sexe"):
            fiable[nom] = self.valide

        return {
            "numero": (self.numero, fiable["numero"]),
            "nom": (self.nom, fiable["nom"]),
            "prenoms": (self.prenoms, fiable["prenoms"]),
            "nationalite": (self.nationalite, fiable["nationalite"]),
            "pays_emission": (self.pays_emission, fiable["pays_emission"]),
            "sexe": (self.sexe, fiable["sexe"]),
            "date_naissance": (self.date_naissance, fiable["date_naissance"]),
            "date_expiration": (self.date_expiration, fiable["date_expiration"]),
        }


def chiffre_controle(donnees: str) -> str:
    total = 0
    for i, caractere in enumerate(donnees):
        if caractere.isdigit():
            valeur = int(caractere)
        elif "A" <= caractere <= "Z":
            valeur = ord(caractere) - 55
        else:
            valeur = 0
        total += valeur * POIDS[i % 3]
    return str(total % 10)


def _controle(donnees: str, chiffre: str) -> bool:
    chiffre = chiffre.translate(VERS_CHIFFRE)
    if chiffre == "<":
        chiffre = "0"
    return chiffre_controle(donnees) == chiffre


def _forcer_chiffres(ligne: str, positions) -> str:
    caracteres = list(ligne)
    for i in positions:
        caracteres[i] = caracteres[i].translate(VERS_CHIFFRE)
    return "".join(caracteres)


def _texte(zone: str) -> str:
    return " ".join(zone.replace("<", " ").split())


def _noms(zone: str) -> tuple[str, str]:
    nom, _, prenoms = zone.translate(VERS_LETTRE).partition("<<")
    return _texte(nom), _texte(prenoms)


def _pays(zone: str) -> str:
    return zone.translate(VERS_LETTRE).replace("<", "")


def _sexe(caractere: str) -> str | None:
    return caractere if caractere in ("M", "F") else None


def _date(aammjj: str, naissance: bool) -> date | None:
    if not re.fullmatch(r"\d{6}", aammjj):
        return None
    aa, mm, jj = int(aammjj[:2]), int(aammjj[2:4]), int(aammjj[4:])
    if naissance:
        siecle = 1900 if aa > date.today().year % 100 else 2000
    else:
        siecle = 2000
    try:
        return date(siecle + aa, mm, jj)
    except ValueError:
        return None


def _numero(principal: str, chiffre: str, suite: str = "") -> tuple[str, str, bool]:
    """
    Renvoie (numéro tel qu'utilisé dans le calcul de contrôle, numéro propre, contrôle ok).
    Un numéro de plus de 9 caractères continue dans la zone facultative, suivi de son chiffre de contrôle.
    """
    if chiffre == "<" and suite[:1] not in ("", "<"):
        etendu = re.match(r"[A-Z0-9]+", suite).group()
        principal, chiffre = principal + etendu[:-1], etendu[-1]

    candidats = (
        principal,
        principal[:1] + principal[1:].translate(VERS_CHIFFRE),
        principal.translate(VERS_CHIFFRE),
    )
    for candidat in candidats:
        if _controle(candidat, chiffre):
            return candidat, candidat.replace("<", ""), True
    return principal, principal.replace("<", ""), False


def _lire_deux_lignes(format_: str, ligne1: str, ligne2: str) -> ResultatMRZ:
    """TD3 (passeport) et TD2 ont la même organisation, seule la longueur change."""
    n = len(ligne2)
    ligne2 = _forcer_chiffres(ligne2, [9, *range(13, 20), *range(21, 28), n - 1])
    brut, numero, numero_ok = _numero(ligne2[0:9], ligne2[9])
    ligne2 = brut + ligne2[9:]

    nom, prenoms = _noms(ligne1[5:])
    return ResultatMRZ(
        format=format_,
        code_document=ligne1[0:2].replace("<", ""),
        pays_emission=_pays(ligne1[2:5]),
        nom=nom,
        prenoms=prenoms,
        numero=numero,
        nationalite=_pays(ligne2[10:13]),
        date_naissance=_date(ligne2[13:19], naissance=True),
        sexe=_sexe(ligne2[20]),
        date_expiration=_date(ligne2[21:27], naissance=False),
        controles={
            "numero": numero_ok,
            "date_naissance": _controle(ligne2[13:19], ligne2[19]),
            "date_expiration": _controle(ligne2[21:27], ligne2[27]),
            "global": _controle(ligne2[0:10] + ligne2[13:20] + ligne2[21:n - 1], ligne2[n - 1]),
        },
    )


def _lire_td1(ligne1: str, ligne2: str, ligne3: str) -> ResultatMRZ:
    ligne2 = _forcer_chiffres(ligne2, [*range(0, 7), *range(8, 15), 29])
    _, numero, numero_ok = _numero(ligne1[5:14], ligne1[14], ligne1[15:30])

    nom, prenoms = _noms(ligne3)
    return ResultatMRZ(
        format="TD1",
        code_document=ligne1[0:2].replace("<", ""),
        pays_emission=_pays(ligne1[2:5]),
        nom=nom,
        prenoms=prenoms,
        numero=numero,
        nationalite=_pays(ligne2[15:18]),
        date_naissance=_date(ligne2[0:6], naissance=True),
        sexe=_sexe(ligne2[7]),
        date_expiration=_date(ligne2[8:14], naissance=False),
        controles={
            "numero": numero_ok,
            "date_naissance": _controle(ligne2[0:6], ligne2[6]),
            "date_expiration": _controle(ligne2[8:14], ligne2[14]),
            "global": _controle(ligne1[5:30] + ligne2[0:7] + ligne2[8:15] + ligne2[18:29], ligne2[29]),
        },
    )


def _lignes_candidates(texte_ocr: str) -> list[str]:
    lignes = []
    for brute in texte_ocr.upper().splitlines():
        ligne = re.sub(r"[^A-Z0-9<]", "", brute.replace("«", "<"))
        if len(ligne) >= 26 and "<" in ligne:
            lignes.append(ligne)
    return lignes


def _ajuster(ligne: str, taille: int) -> str:
    return ligne[:taille].ljust(taille, "<")


def _debut_valide(format_: str, ligne1: str) -> bool:
    if format_ == "TD3":
        return ligne1[0] in ("P", "V")
    return ligne1[0] in ("I", "A", "C")


def lire_mrz(texte_ocr: str) -> ResultatMRZ | None:
    """Cherche une MRZ dans le texte lu par l'OCR et renvoie la lecture la plus cohérente."""
    lignes = _lignes_candidates(texte_ocr)
    meilleur, meilleur_score = None, -1

    for format_, nb_lignes, taille in FORMATS:
        for i in range(len(lignes) - nb_lignes + 1):
            groupe = lignes[i:i + nb_lignes]
            if not all(abs(len(ligne) - taille) <= 3 for ligne in groupe):
                continue
            groupe = [_ajuster(ligne, taille) for ligne in groupe]
            if not _debut_valide(format_, groupe[0]):
                continue

            resultat = _lire_td1(*groupe) if format_ == "TD1" else _lire_deux_lignes(format_, *groupe)
            score = sum(resultat.controles.values())
            if score > meilleur_score:
                meilleur, meilleur_score = resultat, score

    return meilleur
