"""Inscrire une liste d'élèves dans une classe (après l'aperçu du fichier Excel).

Les élèves déjà inscrits dans la classe (même nom, sans tenir compte des accents ni
des majuscules) ne sont pas ajoutés une deuxième fois ; si le fichier donne leur matricule,
il est enregistré (complété ou corrigé). Tout est validé avant d'enregistrer.
"""
from dataclasses import dataclass, replace

from ...domain.entities import Eleve
from ...domain.errors import ErreurValidation, Introuvable
from ..commun.crud import CasUsage


@dataclass
class ResultatImportEleves:
    ajoutes: list[Eleve]
    ignores: list[str]  # déjà inscrits dans la classe (ou en double dans la liste)
    mis_a_jour: list[Eleve]  # déjà inscrits, matricule enregistré


class ImporterEleves(CasUsage):
    def executer(self, classe_id: str, noms: list[str], matricules: list[str] | None = None) -> ResultatImportEleves:
        edt = self.depots.emploi_du_temps.charger()
        if not any(c.id == classe_id for c in edt.classes):
            raise Introuvable("Classe introuvable.")
        matricules = list(matricules or [])
        matricules += [""] * (len(noms) - len(matricules))

        ajoutes, ignores, mis_a_jour = [], [], []
        for nom, matricule in zip(noms, matricules):
            eleve = Eleve(id=None, nom_prenoms=nom, classe_id=classe_id, matricule=matricule).normalise()
            if not eleve.nom_prenoms:
                continue
            existant = next((x for x in edt.eleves if eleve.meme_eleve(x)), None)
            if existant is not None:
                if eleve.matricule and eleve.matricule != existant.matricule and existant not in ajoutes:
                    modifie = replace(existant, matricule=eleve.matricule)
                    if message := modifie.erreur_matricule(edt):
                        raise ErreurValidation(f"« {modifie.nom_prenoms} » : {message}")
                    edt.eleves[edt.eleves.index(existant)] = modifie
                    mis_a_jour = [m for m in mis_a_jour if m.id != modifie.id] + [modifie]
                else:
                    ignores.append(eleve.nom_prenoms)
                continue
            if message := eleve.erreur(edt):
                raise ErreurValidation(f"« {eleve.nom_prenoms} » : {message}")
            eleve = replace(eleve, id=self.depots.generer_id())
            edt.eleves.append(eleve)  # pour repérer les doublons dans la liste elle-même
            ajoutes.append(eleve)

        if ajoutes:
            self.depots.eleves.ajouter_plusieurs(ajoutes)
        for eleve in mis_a_jour:
            self.depots.eleves.modifier(eleve)
        return ResultatImportEleves(ajoutes=ajoutes, ignores=ignores, mis_a_jour=mis_a_jour)
