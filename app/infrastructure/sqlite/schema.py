"""Création des tables, appelée au démarrage (équivalent de create_indexes())."""
from pathlib import Path

from sqlalchemy import Engine, inspect, text

from .modeles import Base

# Colonnes ajoutées après la création de certaines bases : (table, colonne, définition SQL)
COLONNES_AJOUTEES = [
    ("eleves", "matricule", "VARCHAR NOT NULL DEFAULT ''"),
]


def creer_schema(moteur: Engine, chemin: Path) -> bool:
    """Crée les tables manquantes. Renvoie True si la base vient d'être créée (à remplir)."""
    neuve = not chemin.exists()
    Base.metadata.create_all(moteur)
    _ajouter_colonnes_manquantes(moteur)
    return neuve


def _ajouter_colonnes_manquantes(moteur: Engine) -> None:
    """create_all() ne modifie pas une table existante : on ajoute les nouvelles colonnes."""
    inspecteur = inspect(moteur)
    with moteur.begin() as cnx:
        for table, colonne, definition in COLONNES_AJOUTEES:
            if colonne not in {c["name"] for c in inspecteur.get_columns(table)}:
                cnx.execute(text(f"ALTER TABLE {table} ADD COLUMN {colonne} {definition}"))
