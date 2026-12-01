"""Élèves : règles, cas d'usage (faux dépôts) et lecteur Excel réel (fichiers générés avec openpyxl)."""
import io

import pytest
from openpyxl import Workbook

from app.application.classes.supprimer_classe import SupprimerClasse
from app.application.eleves.creer_eleve import CreerEleve
from app.application.eleves.enregistrer_matricules import EnregistrerMatricules
from app.application.eleves.importer_eleves import ImporterEleves
from app.application.eleves.lire_fichier_eleves import LireFichierEleves
from app.application.eleves.lister_eleves import ListerEleves
from app.application.eleves.modifier_eleve import ModifierEleve
from app.domain.entities import Classe, EmploiDuTemps
from app.domain.errors import ErreurValidation, Introuvable
from app.infrastructure.excel.lecteur_eleves import LecteurExcelEleves

from .fakes import faux_depots


@pytest.fixture()
def depots():
    edt = EmploiDuTemps.par_defaut()
    edt.classes.append(Classe(id="c6", nom="6e 1", niveau="Sixième", couleur="#12B886"))
    return faux_depots(edt)


def xlsx(lignes: list[list]) -> bytes:
    wb = Workbook()
    for l in lignes:
        wb.active.append(l)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


# ---------- Règles et cas d'usage ----------
def test_creer_et_doublon_dans_la_classe(depots):
    CreerEleve(depots).executer({"nom_prenoms": "  KOUASSI   Aya Marie ", "classe_id": "c6"})
    with pytest.raises(ErreurValidation, match="déjà inscrit\\(e\\) en 6e 1"):
        CreerEleve(depots).executer({"nom_prenoms": "kouassi aya MARIE", "classe_id": "c6"})
    # même nom dans une autre classe : autorisé
    CreerEleve(depots).executer({"nom_prenoms": "Kouassi Aya Marie", "classe_id": "c1"})


def test_changer_de_classe(depots):
    e = CreerEleve(depots).executer({"nom_prenoms": "Yao Koffi", "classe_id": "c6"})
    assert ModifierEleve(depots).executer(e.id, {"nom_prenoms": "Yao Koffi", "classe_id": "c1"}).classe_id == "c1"
    with pytest.raises(ErreurValidation, match="Choisissez une classe"):
        ModifierEleve(depots).executer(e.id, {"nom_prenoms": "Yao Koffi", "classe_id": "inconnue"})


def test_apercu_puis_import(depots):
    apercu = LireFichierEleves(depots).executer("Yao Koffi\n\nKONÉ Awa\nKone Awa\n".encode(), "liste.xlsx")
    assert apercu.noms == ["Yao Koffi", "KONÉ Awa"] and apercu.doublons_fichier == 1

    CreerEleve(depots).executer({"nom_prenoms": "Yao Koffi", "classe_id": "c6"})
    r = ImporterEleves(depots).executer("c6", apercu.noms + ["Traoré Ali"])
    assert [e.nom_prenoms for e in r.ajoutes] == ["KONÉ Awa", "Traoré Ali"]
    assert r.ignores == ["Yao Koffi"]
    assert [e.nom_prenoms for e in ListerEleves(depots).executer()] == ["KONÉ Awa", "Traoré Ali", "Yao Koffi"]

    with pytest.raises(Introuvable):
        ImporterEleves(depots).executer("inconnue", ["X"])


# ---------- Matricules ----------
def test_matricule_normalise_et_unique(depots):
    e = CreerEleve(depots).executer({"nom_prenoms": "Yao Koffi", "classe_id": "c6", "matricule": " 26436739 y "})
    assert e.matricule == "26436739Y"
    with pytest.raises(ErreurValidation, match="déjà attribué à Yao Koffi"):
        CreerEleve(depots).executer({"nom_prenoms": "Koné Awa", "classe_id": "c1", "matricule": "26436739Y"})
    with pytest.raises(ErreurValidation, match="invalide"):
        CreerEleve(depots).executer({"nom_prenoms": "Koné Awa", "classe_id": "c1", "matricule": "26#43"})
    # sans matricule : permis, plusieurs fois
    CreerEleve(depots).executer({"nom_prenoms": "Koné Awa", "classe_id": "c1"})
    CreerEleve(depots).executer({"nom_prenoms": "Traoré Ali", "classe_id": "c1", "matricule": ""})


def test_import_complete_le_matricule_des_eleves_deja_inscrits(depots):
    ImporterEleves(depots).executer("c6", ["Yao Koffi", "Koné Awa"])
    apercu = LireFichierEleves(depots).executer("YAO Koffi;26436739y\nKoné Awa;\nTraoré Ali;25138335S\n".encode(), "l.xlsx")
    assert apercu.matricules == ["26436739Y", "", "25138335S"]
    r = ImporterEleves(depots).executer("c6", apercu.noms, apercu.matricules)
    assert [(e.nom_prenoms, e.matricule) for e in r.ajoutes] == [("Traoré Ali", "25138335S")]
    assert [(e.nom_prenoms, e.matricule) for e in r.mis_a_jour] == [("Yao Koffi", "26436739Y")]
    assert r.ignores == ["Koné Awa"]
    # réimport identique : plus rien à mettre à jour
    r = ImporterEleves(depots).executer("c6", apercu.noms, apercu.matricules)
    assert r.ajoutes == [] and r.mis_a_jour == []


def test_saisie_groupee_des_matricules(depots):
    a, b = ImporterEleves(depots).executer("c6", ["Yao Koffi", "Koné Awa"]).ajoutes
    modifies = EnregistrerMatricules(depots).executer([{"eleve_id": a.id, "matricule": "111a"}, {"eleve_id": b.id, "matricule": "222B"}])
    assert [e.matricule for e in modifies] == ["111A", "222B"]
    # échanger deux matricules dans la même saisie : permis
    EnregistrerMatricules(depots).executer([{"eleve_id": a.id, "matricule": "222B"}, {"eleve_id": b.id, "matricule": "111A"}])
    # doublon dans la saisie : refusé, rien n'est enregistré
    with pytest.raises(ErreurValidation, match="déjà attribué"):
        EnregistrerMatricules(depots).executer([{"eleve_id": a.id, "matricule": "333"}, {"eleve_id": b.id, "matricule": "333"}])
    assert {e.matricule for e in ListerEleves(depots).executer()} == {"222B", "111A"}
    # vider un matricule
    assert EnregistrerMatricules(depots).executer([{"eleve_id": a.id, "matricule": ""}])[0].matricule == ""
    with pytest.raises(Introuvable):
        EnregistrerMatricules(depots).executer([{"eleve_id": "inconnu", "matricule": "1"}])


def test_fichier_vide_ou_sans_eleve(depots):
    with pytest.raises(ErreurValidation, match="vide"):
        LireFichierEleves(depots).executer(b"", "a.xlsx")
    with pytest.raises(ErreurValidation, match="Aucun élève"):
        LireFichierEleves(depots).executer(b"\n  \n", "a.xlsx")


def test_supprimer_classe_supprime_ses_eleves(depots):
    ImporterEleves(depots).executer("c6", ["A B", "C D"])
    r = SupprimerClasse(depots).executer("c6")
    assert r.eleves_supprimes == 2 and depots.emploi_du_temps.charger().eleves == []


# ---------- Lecteur Excel réel ----------
lecteur = LecteurExcelEleves()


def test_excel_colonne_nom_prenoms_avec_titre_et_autres_colonnes():
    contenu = xlsx([
        ["LISTE DES ÉLÈVES — 6e 1"],
        [],
        ["N°", "Nom_prenoms", "Sexe"],
        [1, "KOUASSI Aya Marie", "F"],
        [2, None, None],
        [3, "  YAO   Koffi ", "M"],
    ])
    assert lecteur.lire_noms(contenu, "6e1.xlsx") == ["KOUASSI Aya Marie", "YAO Koffi"]


@pytest.mark.parametrize("en_tete", ["NOM ET PRÉNOMS", "Nom Prénoms", "noms_et_prenoms"])
def test_excel_variantes_d_en_tete(en_tete):
    assert lecteur.lire_noms(xlsx([[en_tete], ["Traoré Ali"]]), "l.xlsx") == ["Traoré Ali"]


def test_excel_colonnes_nom_et_prenoms_separees():
    assert lecteur.lire_noms(xlsx([["Nom", "Prénoms"], ["KONÉ", "Awa"]]), "l.xlsx") == ["KONÉ Awa"]


def test_excel_une_seule_colonne_sans_en_tete():
    assert lecteur.lire_noms(xlsx([["Yao Koffi"], ["Koné Awa"]]), "l.xlsx") == ["Yao Koffi", "Koné Awa"]


def test_csv_point_virgule_et_accents_windows():
    contenu = "Matricule;Nom_prenoms\n123;Koné Awa\n".encode("cp1252")
    assert lecteur.lire_noms(contenu, "liste.csv") == ["Koné Awa"]
    assert lecteur.lire_eleves(contenu, "liste.csv") == [("Koné Awa", "123")]


@pytest.mark.parametrize("en_tete", ["MATRICULE", "N° Matricule", "Mle"])
def test_excel_colonne_matricule(en_tete):
    contenu = xlsx([["N°", en_tete, "NOM ET PRENOMS"], [1, "26436739Y", "ADJE Prodige"], [2, None, "AGNERO Esly"], [3, 25138335, "YOBO Paul"]])
    assert lecteur.lire_eleves(contenu, "l.xlsx") == [("ADJE Prodige", "26436739Y"), ("AGNERO Esly", ""), ("YOBO Paul", "25138335")]


def test_erreurs_de_fichier():
    with pytest.raises(ErreurValidation, match="introuvable"):
        lecteur.lire_noms(xlsx([["Matricule", "Sexe"], [1, "F"]]), "l.xlsx")
    with pytest.raises(ErreurValidation, match=r"\.xls"):
        lecteur.lire_noms(b"...", "ancien.xls")
    with pytest.raises(ErreurValidation, match="illisible"):
        lecteur.lire_noms(b"pas un excel", "faux.xlsx")
    with pytest.raises(ErreurValidation, match="Choisissez un fichier"):
        lecteur.lire_noms(b"...", "photo.png")


# ---------- Base SQLite créée avant l'ajout du matricule ----------
def test_sqlite_ancienne_base_recoit_la_colonne_matricule(tmp_path):
    from sqlalchemy import inspect, text

    from app.infrastructure.sqlite.client import creer_moteur
    from app.infrastructure.sqlite.schema import creer_schema

    chemin = tmp_path / "ancienne.db"
    moteur = creer_moteur(chemin)
    with moteur.begin() as cnx:
        cnx.execute(text("CREATE TABLE classes (id VARCHAR PRIMARY KEY, nom VARCHAR, niveau VARCHAR, effectif INTEGER, couleur VARCHAR)"))
        cnx.execute(text("CREATE TABLE eleves (id VARCHAR PRIMARY KEY, nom_prenoms VARCHAR, classe_id VARCHAR)"))
        cnx.execute(text("INSERT INTO classes VALUES ('c1', '6e 1', '', NULL, '')"))
        cnx.execute(text("INSERT INTO eleves VALUES ('e1', 'Yao Koffi', 'c1')"))
    creer_schema(moteur, chemin)
    creer_schema(moteur, chemin)  # sans effet la deuxième fois
    assert "matricule" in {c["name"] for c in inspect(moteur).get_columns("eleves")}
    with moteur.connect() as cnx:
        assert cnx.execute(text("SELECT matricule FROM eleves")).scalar() == ""
