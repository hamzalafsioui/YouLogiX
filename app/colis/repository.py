from collections.abc import Sequence
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, joinedload

from app.colis.enums import StatutColis
from app.colis.filters import ColisFilters
from app.colis.models import Colis
from app.core.pagination import SortOrder
from app.historique.models import HistoriqueStatut

SORTABLE_COLUMNS = {
    "id": Colis.id,
    "created_at": Colis.created_at,
    "poids": Colis.poids,
    "statut": Colis.status,
    "priorite": Colis.priorite,
    "ville_destination": Colis.ville_destination,
}

# Many-to-one relations: one JOIN each, avoids N+1 queries in the mapper.
_LOAD_RELATIONS = (
    joinedload(Colis.zone),
    joinedload(Colis.client_expediteur),
    joinedload(Colis.destinataire),
    joinedload(Colis.livreur),
)


def _build_conditions(filters: ColisFilters) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    if filters.statut is not None:
        conditions.append(Colis.status == filters.statut)
    if filters.priorite is not None:
        conditions.append(Colis.priorite == filters.priorite)
    if filters.zone_id is not None:
        conditions.append(Colis.zone_id == filters.zone_id)
    if filters.ville:
        conditions.append(func.lower(Colis.ville_destination) == filters.ville.lower())
    if filters.livreur_id is not None:
        conditions.append(Colis.livreur_id == filters.livreur_id)
    if filters.client_expediteur_id is not None:
        conditions.append(Colis.client_expediteur_id == filters.client_expediteur_id)
    if filters.destinataire_id is not None:
        conditions.append(Colis.destinataire_id == filters.destinataire_id)
    if filters.q:
        conditions.append(Colis.description.ilike(f"%{filters.q}%"))
    return conditions


class ColisRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, colis_id: int) -> Colis | None:
        return self.db.scalar(
            select(Colis).options(*_LOAD_RELATIONS).where(Colis.id == colis_id)
        )

    def get_public_status(
        self, colis_id: int
    ) -> tuple[StatutColis, datetime, str] | None:
        row = self.db.execute(
            select(Colis.status, Colis.created_at, Colis.ville_destination).where(
                Colis.id == colis_id
            )
        ).one_or_none()
        if row is None:
            return None

        status_val, created_at, ville_destination = row
        last_update = self.db.scalar(
            select(HistoriqueStatut.timestamp)
            .where(HistoriqueStatut.colis_id == colis_id)
            .order_by(HistoriqueStatut.timestamp.desc(), HistoriqueStatut.id.desc())
            .limit(1)
        )
        return status_val, last_update or created_at, ville_destination

    def get_for_update(self, colis_id: int) -> Colis | None:
        """Row lock. No JOIN: PostgreSQL refuses FOR UPDATE on an outer join."""
        return self.db.scalar(
            select(Colis)
            .where(Colis.id == colis_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

    def get_page(
        self,
        *,
        filters: ColisFilters,
        offset: int,
        limit: int,
        sort_by: str,
        order: SortOrder,
    ) -> tuple[Sequence[Colis], int]:
        conditions = _build_conditions(filters)
        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = (
            self.db.scalar(
                select(func.count()).select_from(Colis).where(*conditions)
            )
            or 0
        )
        items = self.db.scalars(
            select(Colis)
            .options(*_LOAD_RELATIONS)
            .where(*conditions)
            .order_by(ordering, Colis.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return items, total

    def add(self, colis: Colis) -> Colis:
        self.db.add(colis)
        self.db.flush()
        self.db.refresh(colis)  # loads created_at (server default)
        return colis

    def update(self, colis: Colis, changes: dict[str, Any]) -> Colis:
        for field, value in changes.items():
            setattr(colis, field, value)
        self.db.flush()
        self.db.refresh(colis)  # avoids stale relationships (zone, livreur...)
        return colis

    def delete(self, colis: Colis) -> None:
        self.db.delete(colis)  # history removed by the ORM cascade
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()
