from collections.abc import Sequence
from typing import Any

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.colis.models import Colis
from app.core.pagination import SortOrder
from app.destinataires.models import Destinataire

SORTABLE_COLUMNS = {
    "id": Destinataire.id,
    "nom": Destinataire.nom,
    "prenom": Destinataire.prenom,
}


class DestinataireRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, destinataire_id: int) -> Destinataire | None:
        return self.db.get(Destinataire, destinataire_id)

    def get_page(
        self,
        *,
        offset: int,
        limit: int,
        sort_by: str,
        order: SortOrder,
        q: str | None = None,
    ) -> tuple[Sequence[Destinataire], int]:
        filters = []
        if q:
            pattern = f"%{q}%"
            filters.append(
                or_(
                    Destinataire.nom.ilike(pattern),
                    Destinataire.prenom.ilike(pattern),
                    Destinataire.telephone.ilike(pattern),
                )
            )
        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = (
            self.db.scalar(
                select(func.count()).select_from(Destinataire).where(*filters)
            )
            or 0
        )
        items = self.db.scalars(
            select(Destinataire)
            .where(*filters)
            .order_by(ordering, Destinataire.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return items, total

    def has_colis(self, destinataire_id: int) -> bool:
        return bool(
            self.db.scalar(
                select(exists().where(Colis.destinataire_id == destinataire_id))
            )
        )

    def add(self, destinataire: Destinataire) -> Destinataire:
        self.db.add(destinataire)
        self.db.flush()
        return destinataire

    def update(
        self, destinataire: Destinataire, changes: dict[str, Any]
    ) -> Destinataire:
        for field, value in changes.items():
            setattr(destinataire, field, value)
        self.db.flush()
        return destinataire

    def delete(self, destinataire: Destinataire) -> None:
        self.db.delete(destinataire)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()
