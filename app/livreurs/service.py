import logging
from collections.abc import Sequence

from app.core.exceptions import NotFoundException, ResourceInUseException
from app.core.pagination import PaginationParams, SortOrder
from app.livreurs.models import Livreur
from app.livreurs.repository import LivreurRepository
from app.livreurs.schemas import LivreurCreate, LivreurUpdate
from app.zones.repository import ZoneRepository

logger = logging.getLogger(__name__)


class LivreurService:
    def __init__(
        self, repository: LivreurRepository, zone_repository: ZoneRepository
    ) -> None:
        self.repository = repository
        self.zone_repository = zone_repository

    def create(self, data: LivreurCreate) -> Livreur:
        self._ensure_zone_exists(data.zone_assignee_id)
        livreur = self.repository.add(Livreur(**data.model_dump()))
        self.repository.commit()
        logger.info(
            "Livreur created id=%s zone=%s", livreur.id, livreur.zone_assignee_id
        )
        return livreur

    def get(self, livreur_id: int) -> Livreur:
        livreur = self.repository.get(livreur_id)
        if livreur is None:
            raise NotFoundException(f"Livreur {livreur_id} introuvable")
        return livreur

    def list(
        self,
        params: PaginationParams,
        sort_by: str,
        order: SortOrder,
        q: str | None,
        zone_id: int | None,
    ) -> tuple[Sequence[Livreur], int]:
        return self.repository.get_page(
            offset=params.offset,
            limit=params.size,
            sort_by=sort_by,
            order=order,
            q=q,
            zone_id=zone_id,
        )

    def update(self, livreur_id: int, data: LivreurUpdate) -> Livreur:
        livreur = self.get(livreur_id)
        changes = data.model_dump(exclude_unset=True)
        if "zone_assignee_id" in changes:
            self._ensure_zone_exists(changes["zone_assignee_id"])
        self.repository.update(livreur, changes)
        self.repository.commit()
        logger.info("Livreur updated id=%s fields=%s", livreur.id, list(changes))
        return livreur

    def delete(self, livreur_id: int) -> None:
        livreur = self.get(livreur_id)
        if self.repository.has_active_colis(livreur_id):
            raise ResourceInUseException(
                f"Le livreur {livreur_id} a des colis non livres et ne peut pas etre supprime"
            )
        self.repository.delete(livreur)
        self.repository.commit()
        logger.info("Livreur deleted id=%s", livreur_id)

    def _ensure_zone_exists(self, zone_id: int | None) -> None:
        if zone_id is not None and self.zone_repository.get(zone_id) is None:
            raise NotFoundException(f"Zone {zone_id} introuvable")
