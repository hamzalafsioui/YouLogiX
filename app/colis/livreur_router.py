from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.colis.dependencies import get_colis_service
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.filters import ColisFilters
from app.colis.mapper import to_colis_out, to_colis_page
from app.colis.schemas import ColisOut, StatutUpdate
from app.colis.service import ColisService
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page, PaginationParams, SortOrder, get_pagination

router = APIRouter(
    prefix="/livreurs/{livreur_id}/colis",
    tags=["Livreur Delivery Route"],
    responses=ERROR_RESPONSES,
)


@router.get("", response_model=Page[ColisOut], summary="List assigned colis")
def list_my_colis(
    livreur_id: int,
    statut: StatutColis | None = Query(None, description="Filter by status"),
    priorite: PrioriteColis | None = Query(None, description="Filter by priority"),
    pagination: PaginationParams = Depends(get_pagination),
    sort_by: Literal["id", "created_at", "priorite", "ville_destination"] = "priorite",
    order: SortOrder = SortOrder.DESC,
    current_user: Utilisateur = Depends(
        require_roles(RoleUtilisateur.LIVREUR, RoleUtilisateur.GESTIONNAIRE)
    ),
    service: ColisService = Depends(get_colis_service),
) -> Page[ColisOut]:
    filters = ColisFilters(statut=statut, priorite=priorite)
    items, total = service.list_for_livreur(
        livreur_id, filters, pagination, sort_by, order, current_user=current_user
    )
    return to_colis_page(items, total, pagination)


@router.patch(
    "/{colis_id}/statut",
    response_model=ColisOut,
    summary="Update status of an assigned colis",
)
def change_my_colis_status(
    livreur_id: int,
    colis_id: int,
    payload: StatutUpdate,
    current_user: Utilisateur = Depends(
        require_roles(RoleUtilisateur.LIVREUR, RoleUtilisateur.GESTIONNAIRE)
    ),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(
        service.change_status_as_livreur(
            livreur_id, colis_id, payload.nouveau_statut, current_user=current_user
        )
    )
