"""Bavardages : pointage par classe et jour de cours, règles et suppressions en cascade (faux dépôts)."""
from dataclasses import asdict

import pytest

from app.application.bavardages.enregistrer_bavardages import EnregistrerBavardages
from app.application.classes.supprimer_classe import SupprimerClasse
from app.application.eleves.importer_eleves import ImporterEleves
from app.application.eleves.modifier_eleve import ModifierEleve
from app.application.eleves.supprimer_eleve import SupprimerEleve
from app.application.emploi_du_temps.importer_emploi_du_temps import ImporterEmploiDuTemps
from app.application.emploi_du_temps.lire_emploi_du_temps import LireEmploiDuTemps
from app.domain.entities import Bavardage, Classe, EmploiDuTemps
from app.domain.errors import ErreurValidation

from .fakes import faux_depots


@pytest.fixture()
def depots():
    edt = EmploiDuTemps.par_defaut()
    edt.classes.append(Classe(id="c6", nom="6e 1", couleur="#12B886"))
    d = faux_depots(edt)
    ImporterEleves(d).executer("c1", ["Koné Awa", "Yao Koffi"])  # id1, id2
    ImporterEleves(d).executer("c6", ["Traoré Ali"])  # id3
    return d


def pointer(depots, eleves, date="2026-10-05", classe="c1"):
    return EnregistrerBavardages(depots).executer(classe, date, eleves)


def bavardages(depots):
    return sorted((b.classe_id, b.eleve_id, b.date) for b in LireEmploiDuTemps(depots).executer().bavardages)


def test_trimestre_deduit_de_la_date():
    assert Bavardage(None, "c1", "e", "2026-10-05").trimestre == 1
    assert Bavardage(None, "c1", "e", "2026-12-07").trimestre == 2
    assert Bavardage(None, "c1", "e", "2027-03-13").trimestre is None  # vacances


def test_pointage_remplace_celui_du_jour(depots):
    assert [b.eleve_id for b in pointer(depots, ["id1", "id2"])] == ["id1", "id2"]
    pointer(depots, ["id1"], date="2026-10-06")
    pointer(depots, ["id2"])  # corrige le 05/10 sans toucher au 06/10
    assert bavardages(depots) == [("c1", "id1", "2026-10-06"), ("c1", "id2", "2026-10-05")]
    pointer(depots, [])  # liste vide : efface le pointage du jour
    assert bavardages(depots) == [("c1", "id1", "2026-10-06")]


def test_pointage_par_classe(depots):
    pointer(depots, ["id1"])
    pointer(depots, ["id3"], classe="c6")  # même jour, autre classe : indépendant
    pointer(depots, [], classe="c6")
    assert bavardages(depots) == [("c1", "id1", "2026-10-05")]


def test_pointage_refuse(depots):
    pointer(depots, ["id1"])
    with pytest.raises(ErreurValidation, match="Traoré Ali n'est pas inscrit\\(e\\) en Tle D"):
        pointer(depots, ["id2", "id3"])
    with pytest.raises(ErreurValidation, match="deux fois"):
        pointer(depots, ["id2", "id2"])
    with pytest.raises(ErreurValidation, match="Choisissez une classe"):
        pointer(depots, [], classe="inconnue")
    with pytest.raises(ErreurValidation, match="format AAAA-MM-JJ"):
        pointer(depots, ["id1"], date="05/10/2026")
    with pytest.raises(ErreurValidation, match="dans un trimestre"):
        pointer(depots, ["id1"], date="2027-07-01")
    assert bavardages(depots) == [("c1", "id1", "2026-10-05")]  # tout ou rien


def test_cascades(depots):
    pointer(depots, ["id1", "id2"])
    pointer(depots, ["id2"], date="2026-10-06")
    assert SupprimerEleve(depots).executer("id2").bavardages_supprimes == 2

    ModifierEleve(depots).executer("id1", {"nom_prenoms": "Koné Awa", "classe_id": "c6"})  # change de classe
    assert bavardages(depots) == []

    pointer(depots, ["id1", "id3"], classe="c6")
    assert SupprimerClasse(depots).executer("c6").bavardages_supprimes == 2
    assert bavardages(depots) == []


def test_import_sauvegarde_avec_bavardages(depots):
    pointer(depots, ["id1"])
    sauvegarde = asdict(LireEmploiDuTemps(depots).executer())
    assert len(ImporterEmploiDuTemps(depots).executer(sauvegarde).bavardages) == 1

    sauvegarde["bavardages"].append(dict(sauvegarde["bavardages"][0], id="autre"))
    with pytest.raises(ErreurValidation, match="deux fois le même élève le même jour"):
        ImporterEmploiDuTemps(depots).executer(sauvegarde)

    del sauvegarde["bavardages"]  # anciennes sauvegardes : sans bavardages
    assert ImporterEmploiDuTemps(depots).executer(sauvegarde).bavardages == []
