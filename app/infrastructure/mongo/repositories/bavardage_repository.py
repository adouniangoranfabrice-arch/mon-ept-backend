"""Stockage MongoDB des bavardages (collection « bavardages »)."""
from pymongo.database import Database

from ....domain.entities import Bavardage
from ..client import supporte_transactions
from .base import vers_document


class MongoBavardageRepository:
    def __init__(self, db: Database):
        self._db = db
        self._col = db.bavardages

    def remplacer_pour_cours(self, classe_id: str, date: str, bavardages: list[Bavardage]) -> None:
        def remplacer(session=None):
            self._col.delete_many({"classe_id": classe_id, "date": date}, session=session)
            if bavardages:
                self._col.insert_many([vers_document(b) for b in bavardages], session=session)

        if supporte_transactions(self._db):  # Atlas : tout ou rien
            with self._db.client.start_session() as session:
                session.with_transaction(lambda s: remplacer(s))
        else:
            remplacer()

    def supprimer_par_classe(self, classe_id: str) -> int:
        return self._col.delete_many({"classe_id": classe_id}).deleted_count

    def supprimer_par_eleves(self, eleve_ids: list[str]) -> int:
        if not eleve_ids:
            return 0
        return self._col.delete_many({"eleve_id": {"$in": eleve_ids}}).deleted_count
