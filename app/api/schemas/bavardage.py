from pydantic import BaseModel, ConfigDict, Field

from .commun import Entree, Sortie


class BavardageIn(Entree):
    """Bavardage complet (import d'une sauvegarde)."""

    classe_id: str = ""
    eleve_id: str = ""
    date: str = ""


class BavardageOut(Sortie):
    id: str
    classe_id: str
    eleve_id: str
    date: str


class PointageBavardagesIn(BaseModel):
    """Pointage d'un cours : les élèves cochés (liste vide = personne n'a bavardé)."""

    model_config = ConfigDict(str_strip_whitespace=True)
    classe_id: str
    date: str
    eleve_ids: list[str] = Field(default=[], max_length=500)
