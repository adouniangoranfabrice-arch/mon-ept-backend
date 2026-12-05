"""Bavardage : un élève a bavardé pendant le cours de sa classe, tel jour.

Le trimestre n'est pas stocké : il se déduit de la date (calendrier de l'année scolaire).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, ClassVar

from .commun import texte
from .evaluation import ANNEE_SCOLAIRE, DATE_RE, trimestre_de

if TYPE_CHECKING:
    from .emploi_du_temps import EmploiDuTemps


@dataclass
class Bavardage:
    TABLE: ClassVar[str] = "bavardages"

    id: str | None
    classe_id: str
    eleve_id: str
    date: str  # jour du cours, "AAAA-MM-JJ"

    def normalise(self) -> Bavardage:
        return replace(self, classe_id=texte(self.classe_id), eleve_id=texte(self.eleve_id), date=texte(self.date))

    @property
    def trimestre(self) -> int | None:
        return trimestre_de(self.date)

    def erreur_cours(self, edt: EmploiDuTemps) -> str | None:
        """Classe et date du cours (vérifiées même quand aucun élève n'est coché)."""
        if self.classe_id not in edt.par_id("classes"):
            return "Choisissez une classe."
        if not DATE_RE.match(self.date):
            return "La date du cours doit être au format AAAA-MM-JJ."
        if self.trimestre is None:
            return f"La date du cours doit être dans un trimestre de l'année scolaire {ANNEE_SCOLAIRE}."
        return None

    def erreur(self, edt: EmploiDuTemps) -> str | None:
        """Unicité (un pointage par élève et par jour) : vérifiée par l'import et la saisie."""
        if message := self.erreur_cours(edt):
            return message
        eleve = edt.par_id("eleves").get(self.eleve_id)
        if eleve is None:
            return "Élève introuvable."
        if eleve.classe_id != self.classe_id:
            classe = edt.par_id("classes")[self.classe_id]
            return f"{eleve.nom_prenoms} n'est pas inscrit(e) en {classe.nom}."
        return None
