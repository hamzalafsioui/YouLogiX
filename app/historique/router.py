from typing import Literal

from fastapi import APIRouter, Depends

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page, PaginationParams, SortOrder, get_pagination
from app.historique.dependencies import get_historique_service
from app.historique.mapper import to_historique_page
from app.historique.schemas import HistoriqueOut
from app.historique.service import HistoriqueService

router = APIRouter(
    prefix="/colis/{colis_id}/historique",
    tags=["Historique"],
    responses=ERROR_RESPONSES,
    dependencies=[Depends(require_roles(RoleUtilisateur.GESTIONNAIRE))],
)


@router.get(
    "",
    response_model=Page[HistoriqueOut],
    summary="Get colis status history",
)
def get_colis_history(
    colis_id: int,
    pagination: PaginationParams = Depends(get_pagination),
    sort_by: Literal["timestamp", "id"] = "timestamp",
    order: SortOrder = SortOrder.DESC,
    service: HistoriqueService = Depends(get_historique_service),
) -> Page[HistoriqueOut]:
    items, total = service.list_for_colis(colis_id, pagination, sort_by, order)
    return to_historique_page(items, total, pagination)
