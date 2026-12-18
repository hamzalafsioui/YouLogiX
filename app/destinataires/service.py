import logging
from collections.abc import Sequence

from app.core.exceptions import NotFoundException, ResourceInUseException
from app.core.pagination import PaginationParams, SortOrder
from app.destinataires.models import Destinataire
from app.destinataires.repository import DestinataireRepository
from app.destinataires.schemas import DestinataireCreate, DestinataireUpdate

logger = logging.getLogger(__name__)


class DestinataireService:
    def __init__(self, repository: DestinataireRepository) -> None:
        self.repository = repository

    def create(self, data: DestinataireCreate) -> Destinataire:
        destinataire = self.repository.add(Destinataire(**data.model_dump()))
        self.repository.commit()
        logger.info("Destinataire created id=%s", destinataire.id)
        return destinataire

    def get(self, destinataire_id: int) -> Destinataire:
        destinataire = self.repository.get(destinataire_id)
        if destinataire is None:
            raise NotFoundException(
                f"Destinataire {destinataire_id} introuvable"
            )
        return destinataire

    def list(
        self,
        params: PaginationParams,
        sort_by: str,
        order: SortOrder,
        q: str | None,
    ) -> tuple[Sequence[Destinataire], int]:
        return self.repository.get_page(
            offset=params.offset, limit=params.size, sort_by=sort_by, order=order, q=q
        )

    def update(
        self, destinataire_id: int, data: DestinataireUpdate
    ) -> Destinataire:
        destinataire = self.get(destinataire_id)
        changes = data.model_dump(exclude_unset=True)
        self.repository.update(destinataire, changes)
        self.repository.commit()
        logger.info(
            "Destinataire updated id=%s champs=%s",
            destinataire.id,
            list(changes),
        )
        return destinataire

    def delete(self, destinataire_id: int) -> None:
        destinataire = self.get(destinataire_id)
        if self.repository.has_colis(destinataire_id):
            raise ResourceInUseException(
                f"Le destinataire {destinataire_id} possede des colis et ne peut pas etre supprime"
            )
        self.repository.delete(destinataire)
        self.repository.commit()
        logger.info("Destinataire deleted id=%s", destinataire_id)
