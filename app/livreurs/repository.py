from collections.abc import Sequence
from typing import Any

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.colis.enums import StatutColis
from app.colis.models import Colis
from app.core.pagination import SortOrder
from app.livreurs.models import Livreur

SORTABLE_COLUMNS = {
    "id": Livreur.id,
    "nom": Livreur.nom,
    "prenom": Livreur.prenom,
}


class LivreurRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, livreur_id: int) -> Livreur | None:
        return self.db.get(Livreur, livreur_id)

    def get_page(
        self,
        *,
        offset: int,
        limit: int,
        sort_by: str,
        order: SortOrder,
        q: str | None = None,
        zone_id: int | None = None,
    ) -> tuple[Sequence[Livreur], int]:
        filters = []
        if q:
            pattern = f"%{q}%"
            filters.append(or_(Livreur.nom.ilike(pattern), Livreur.prenom.ilike(pattern)))
        if zone_id is not None:
            filters.append(Livreur.zone_assignee_id == zone_id)

        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = (
            self.db.scalar(select(func.count()).select_from(Livreur).where(*filters))
            or 0
        )
        items = self.db.scalars(
            select(Livreur)
            .options(selectinload(Livreur.zone_assignee))  # avoids N+1 queries
            .where(*filters)
            .order_by(ordering, Livreur.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return items, total

    def has_active_colis(self, livreur_id: int) -> bool:
        """True if at least one colis assigned to this livreur is not delivered yet"""
        return bool(
            self.db.scalar(
                select(
                    exists().where(
                        Colis.livreur_id == livreur_id,
                        Colis.status != StatutColis.LIVRE,
                    )
                )
            )
        )

    def add(self, livreur: Livreur) -> Livreur:
        self.db.add(livreur)
        self.db.flush()
        self.db.refresh(livreur)  # reloads the zone_assignee relationship
        return livreur

    def update(self, livreur: Livreur, changes: dict[str, Any]) -> Livreur:
        for field, value in changes.items():
            setattr(livreur, field, value)
        self.db.flush()
        self.db.refresh(livreur)
        return livreur

    def delete(self, livreur: Livreur) -> None:
        self.db.delete(livreur)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()
