"""Enregistrer les matricules de plusieurs élèves d'un coup (tableau de saisie).

Un matricule vide efface celui de l'élève. Tout est validé avant d'enregistrer (tout ou rien) :
format, et pas deux élèves avec le même matricule.
"""
from dataclasses import replace

from ...domain.entities import Eleve
from ...domain.entities.eleve import nettoyer_matricule
from ...domain.errors import ErreurValidation, Introuvable
from ..commun.crud import CasUsage


class EnregistrerMatricules(CasUsage):
    def executer(self, saisies: list[dict]) -> list[Eleve]:
        edt = self.depots.emploi_du_temps.charger()
        index = edt.par_id("eleves")

        modifies, vus = {}, set()
        for saisie in saisies:
            eleve_id = saisie.get("eleve_id", "")
            if eleve_id in vus:
                raise ErreurValidation("Un élève apparaît deux fois dans la saisie.")
            vus.add(eleve_id)
            if eleve_id not in index:
                raise Introuvable("Élève introuvable.")
            matricule = nettoyer_matricule(saisie.get("matricule"))
            if matricule != index[eleve_id].matricule:
                modifies[eleve_id] = replace(index[eleve_id], matricule=matricule)

        # Contrôle sur l'état final : permet d'échanger deux matricules dans la même saisie
        edt.eleves = [modifies.get(e.id, e) for e in edt.eleves]
        for eleve in modifies.values():
            if message := eleve.erreur_matricule(edt):
                raise ErreurValidation(f"{eleve.nom_prenoms} : {message}")

        for eleve in modifies.values():
            self.depots.eleves.modifier(eleve)
        return list(modifies.values())
