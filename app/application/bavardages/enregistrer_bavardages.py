"""Pointer les bavardages d'un cours : une classe, un jour, la liste des élèves qui ont bavardé.

Remplace le pointage de ce jour pour cette classe : un élève non coché n'a pas bavardé,
une liste vide efface le pointage. Tout est validé avant d'enregistrer (tout ou rien).
"""
from ...domain.entities import Bavardage
from ...domain.errors import ErreurValidation
from ..commun.crud import CasUsage


class EnregistrerBavardages(CasUsage):
    def executer(self, classe_id: str, date: str, eleve_ids: list[str]) -> list[Bavardage]:
        edt = self.depots.emploi_du_temps.charger()
        cours = Bavardage(id=None, classe_id=classe_id, eleve_id="", date=date).normalise()
        if message := cours.erreur_cours(edt):
            raise ErreurValidation(message)

        if len(set(eleve_ids)) != len(eleve_ids):
            raise ErreurValidation("Un élève apparaît deux fois dans le pointage.")
        bavardages = []
        for eleve_id in eleve_ids:
            bavardage = Bavardage(id=None, classe_id=cours.classe_id, eleve_id=eleve_id, date=cours.date).normalise()
            edt.verifier(bavardage)
            bavardages.append(bavardage)

        bavardages = [
            Bavardage(id=self.depots.generer_id(), classe_id=b.classe_id, eleve_id=b.eleve_id, date=b.date) for b in bavardages
        ]
        self.depots.bavardages.remplacer_pour_cours(cours.classe_id, cours.date, bavardages)
        return bavardages
