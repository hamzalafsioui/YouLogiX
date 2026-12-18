from collections.abc import Sequence

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.colis.models import Colis
from app.core.pagination import SortOrder
from app.historique.models import HistoriqueStatut

SORTABLE_COLUMNS = {
    "timestamp": HistoriqueStatut.timestamp,
    "id": HistoriqueStatut.id,
}


class HistoriqueRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, entry: HistoriqueStatut) -> HistoriqueStatut:
        """Flush only: the commit belongs to the service (shared transaction)."""
        self.db.add(entry)
        self.db.flush()
        return entry

    def colis_exists(self, colis_id: int) -> bool:
        return bool(self.db.scalar(select(exists().where(Colis.id == colis_id))))

    def get_page_by_colis(
        self, colis_id: int, *, offset: int, limit: int, sort_by: str, order: SortOrder
    ) -> tuple[Sequence[HistoriqueStatut], int]:
        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = (
            self.db.scalar(
                select(func.count())
                .select_from(HistoriqueStatut)
                .where(HistoriqueStatut.colis_id == colis_id)
            )
            or 0
        )
        items = self.db.scalars(
            select(HistoriqueStatut)
            .where(HistoriqueStatut.colis_id == colis_id)
            .order_by(ordering, HistoriqueStatut.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return items, total
