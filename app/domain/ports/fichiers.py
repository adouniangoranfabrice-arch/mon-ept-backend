"""Lecture de fichiers fournis par l'utilisateur (implémentation : infrastructure/excel/)."""
from typing import Protocol


class LecteurListeEleves(Protocol):
    def lire_eleves(self, contenu: bytes, nom_fichier: str) -> list[tuple[str, str]]:
        """(Nom et prénoms, matricule) de chaque élève du fichier, dans l'ordre.
        Le matricule vaut "" si le fichier n'a pas de colonne « Matricule ».

        Lève ErreurValidation si le fichier est illisible ou si la colonne des noms est introuvable.
        """
        ...
