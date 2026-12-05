"""Stockage SQLite des bavardages."""
from dataclasses import asdict

from sqlalchemy import delete
from sqlalchemy.orm import sessionmaker

from ....domain.entities import Bavardage
from ..modeles import BavardageModele
from .base import valider


class SqlBavardageRepository:
    def __init__(self, sessions: sessionmaker):
        self._sessions = sessions

    def remplacer_pour_cours(self, classe_id: str, date: str, bavardages: list[Bavardage]) -> None:
        with self._sessions() as s:  # une seule transaction
            s.execute(delete(BavardageModele).where(BavardageModele.classe_id == classe_id, BavardageModele.date == date))
            s.add_all(BavardageModele(**asdict(b)) for b in bavardages)
            valider(s)

    def supprimer_par_classe(self, classe_id: str) -> int:
        with self._sessions() as s:
            n = s.execute(delete(BavardageModele).where(BavardageModele.classe_id == classe_id)).rowcount
            valider(s)
            return n

    def supprimer_par_eleves(self, eleve_ids: list[str]) -> int:
        if not eleve_ids:
            return 0
        with self._sessions() as s:
            n = s.execute(delete(BavardageModele).where(BavardageModele.eleve_id.in_(eleve_ids))).rowcount
            valider(s)
            return n
