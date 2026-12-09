"""
Lecture par règles (expressions régulières) des CNI burkinabè sans MRZ exploitable.
Repris du module CniScan de VisioID. Gère l'ancienne CNI (numéro B...) et la nouvelle (17 chiffres).
"""

import re

# Indices tolérants aux erreurs courantes de l'OCR (I/1/l, E/3, accents perdus)
INDICES_CNI = [
    r"[I1L|][D][E3É][N][T][I1L|][T]",
    r"NATIONALE",
    r"N[ÉE3]\s*\(?\s*E?\s*\)?\s*LE\b",
    r"EXPIRE\s*LE",
    r"D[ÉE3]LIVR[ÉE3]+E?\s*LE",
    r"(?<![A-Z0-9])B\d{6,}",
    r"(?<!\d)\d{17}(?!\d)",
    r"\bI[D<]\s*<?\s*BFA",
]

INDICES_PASSEPORT = [
    r"PASS[E3]?PORT",
    r"P\s*<\s*[A-Z<]{3}",
]


def detecter_type(texte: str) -> str | None:
    t = texte.upper()
    score_cni = sum(1 for motif in INDICES_CNI if re.search(motif, t))
    score_passeport = sum(1 for motif in INDICES_PASSEPORT if re.search(motif, t))

    if score_passeport:
        return "cni" if score_cni >= 3 else "passeport"
    if score_cni:
        return "cni"
    return None


def _premier(motif: str, texte: str) -> str | None:
    trouve = re.search(motif, texte, re.IGNORECASE)
    return trouve.group(1).strip() if trouve else None


def _premiere_ligne(valeur: str | None) -> str | None:
    if not valeur:
        return None
    return valeur.split("\n")[0].strip() or None


def extraire_regles_cni(texte: str) -> dict:
    nouvelle = "IDENTITY CARD" in texte.upper()

    nom = _premier(r"\bNom\s*[:\-]?\s*([A-Za-zÀ-ÿ]+)", texte)
    prenoms = _premiere_ligne(_premier(r"Pr[ée]noms?\s*[:\-]?\s*([A-Za-zÀ-ÿ\s\-]+)", texte))
    sexe = _premier(r"Sexe\s*[:\-]?\s*([MF])", texte)
    profession = _premier(r"Profession\s*[:\-]?\s*([A-Za-zÀ-ÿ]+)", texte)

    if nouvelle:
        motif_naissance = r"N[ée].{0,4}le\s*[:\-]?\s*([\d/\s]+)"
        motif_lieu = r"N[ée].{0,4}le\s*[:\-]?\s*[\d/\s]+[AÀ]\s*[:\-]?\s*([A-Za-zÀ-ÿ\s'\-]+)"
    else:
        motif_naissance = r"N[ée]\(e\)\s*le\s*[:\-]?\s*([\d/\s]+)"
        motif_lieu = r"N[ée]\(e\)\s*le\s*[:\-]?\s*[\d/\s]+[AÀ]\s+([A-Za-zÀ-ÿ\s'\-]+)"

    date_naissance = _premier(motif_naissance, texte)
    if date_naissance:
        date_naissance = re.split(r"[AÀ]", date_naissance)[0].replace(" ", "")

    numero = (
        _premier(r"Expire\s*le\s*[:\-]?\s*[\d/]+\s+(B\d+)", texte)
        or _premier(r"\b(B\d+)\b", texte)
        or _premier(r"(?<!\d)(\d{17})(?!\d)", texte)
    )

    return {
        "nom": nom,
        "prenoms": prenoms,
        "numero": numero,
        "nationalite": "BFA",
        "pays_emission": "BFA",
        "date_naissance": date_naissance,
        "lieu_naissance": _premiere_ligne(_premier(motif_lieu, texte)),
        "sexe": sexe.upper() if sexe else None,
        "profession": profession,
        "date_delivrance": _premier(r"D[ée]livr[ée]+e?\s*le\s*[:\-]?\s*[\-\s]*([\d/]+)", texte),
        "date_expiration": _premier(r"Expire\s*le\s*[:\-]?\s*([\d/]+)", texte),
    }


def regles_fiables(resultat: dict) -> bool:
    """Vrai si les règles ont trouvé un vrai numéro de CNI et au moins un autre champ clé."""
    numero = resultat.get("numero") or ""
    numero_ok = bool(re.fullmatch(r"B\d{6,}|\d{17}", numero, re.IGNORECASE))
    autre_champ = any(resultat.get(champ) for champ in ("nom", "prenoms", "date_naissance"))
    return numero_ok and autre_champ
