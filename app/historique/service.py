from collections.abc import Sequence

from app.core.exceptions import NotFoundException
from app.core.pagination import PaginationParams, SortOrder
from app.historique.models import HistoriqueStatut
from app.historique.repository import HistoriqueRepository


class HistoriqueService:
    def __init__(self, repository: HistoriqueRepository) -> None:
        self.repository = repository

    def list_for_colis(
        self, colis_id: int, params: PaginationParams, sort_by: str, order: SortOrder
    ) -> tuple[Sequence[HistoriqueStatut], int]:
        if not self.repository.colis_exists(colis_id):
            raise NotFoundException(f"Colis {colis_id} not found")
        return self.repository.get_page_by_colis(
            colis_id,
            offset=params.offset,
            limit=params.size,
            sort_by=sort_by,
            order=order,
        )
