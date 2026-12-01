from pydantic import BaseModel, Field

from .commun import Entree, Sortie


class EleveIn(Entree):
    nom_prenoms: str = ""
    classe_id: str = ""
    matricule: str = ""


class EleveOut(Sortie):
    id: str
    nom_prenoms: str
    classe_id: str
    matricule: str = ""


class ApercuFichierOut(Sortie):
    """Résultat de la lecture du fichier Excel, avant import."""

    noms: list[str]
    matricules: list[str]  # même ordre que `noms` ; "" si absent du fichier
    doublons_fichier: int


class ImportElevesIn(BaseModel):
    classe_id: str
    noms: list[str] = Field(max_length=2000)
    matricules: list[str] = Field(default=[], max_length=2000)  # même ordre que `noms` (facultatif)


class ImportElevesOut(Sortie):
    ajoutes: list[EleveOut]
    ignores: list[str]
    mis_a_jour: list[EleveOut] = []  # élèves déjà inscrits dont le matricule a été complété


class MatriculeIn(BaseModel):
    eleve_id: str
    matricule: str = ""


class MatriculesIn(BaseModel):
    matricules: list[MatriculeIn] = Field(max_length=2000)
