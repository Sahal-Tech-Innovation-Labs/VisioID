from typing import Literal

from pydantic import BaseModel

TypeDocument = Literal["cni", "passeport", "carte_sejour", "autre"]


class ChampExtrait(BaseModel):
    valeur: str
    source: Literal["mrz", "regles", "ia"]
    a_verifier: bool


class ChampsExtraits(BaseModel):
    nom: ChampExtrait | None = None
    prenoms: ChampExtrait | None = None
    numero: ChampExtrait | None = None
    nationalite: ChampExtrait | None = None
    pays_emission: ChampExtrait | None = None
    sexe: ChampExtrait | None = None
    date_naissance: ChampExtrait | None = None
    lieu_naissance: ChampExtrait | None = None
    profession: ChampExtrait | None = None
    date_delivrance: ChampExtrait | None = None
    date_expiration: ChampExtrait | None = None


class ResultatExtraction(BaseModel):
    type_document: TypeDocument | None
    champs: ChampsExtraits
    mrz_lue: bool
    mrz_valide: bool
    alertes: list[str]
