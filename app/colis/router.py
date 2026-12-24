from typing import Literal

from fastapi import APIRouter, Depends, Response, status

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.auth.models import Utilisateur
from app.colis.dependencies import get_colis_filters, get_colis_service
from app.colis.filters import ColisFilters
from app.colis.mapper import to_colis_out, to_colis_page
from app.colis.schemas import (
    AssignRequest,
    ColisCreate,
    ColisOut,
    ColisUpdate,
    StatutUpdate,
)
from app.colis.service import ColisService
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page, PaginationParams, SortOrder, get_pagination

router = APIRouter(prefix="/colis", tags=["Colis"], responses=ERROR_RESPONSES)


@router.post(
    "",
    response_model=ColisOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a colis",
)
def create_colis(
    payload: ColisCreate,
    current_user: Utilisateur = Depends(
        require_roles(RoleUtilisateur.GESTIONNAIRE, RoleUtilisateur.CLIENT_EXPEDITEUR)
    ),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(service.create(payload, current_user=current_user))


@router.get(
    "",
    response_model=Page[ColisOut],
    summary="List, filter, and sort colis",
)
def list_colis(
    filters: ColisFilters = Depends(get_colis_filters),
    pagination: PaginationParams = Depends(get_pagination),
    sort_by: Literal[
        "id", "created_at", "poids", "statut", "priorite", "ville_destination"
    ] = "created_at",
    order: SortOrder = SortOrder.DESC,
    current_user: Utilisateur = Depends(
        require_roles(RoleUtilisateur.GESTIONNAIRE, RoleUtilisateur.CLIENT_EXPEDITEUR)
    ),
    service: ColisService = Depends(get_colis_service),
) -> Page[ColisOut]:
    items, total = service.list_colis(
        filters, pagination, sort_by, order, current_user=current_user
    )
    return to_colis_page(items, total, pagination)


@router.get("/{colis_id}", response_model=ColisOut, summary="Get colis details")
def get_colis(
    colis_id: int,
    current_user: Utilisateur = Depends(
        require_roles(RoleUtilisateur.GESTIONNAIRE, RoleUtilisateur.CLIENT_EXPEDITEUR)
    ),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(service.get(colis_id, current_user=current_user))


@router.put("/{colis_id}", response_model=ColisOut, summary="Update a colis")
def update_colis(
    colis_id: int,
    payload: ColisUpdate,
    _: Utilisateur = Depends(require_roles(RoleUtilisateur.GESTIONNAIRE)),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(service.update(colis_id, payload))


@router.delete(
    "/{colis_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a colis",
)
def delete_colis(
    colis_id: int,
    _: Utilisateur = Depends(require_roles(RoleUtilisateur.GESTIONNAIRE)),
    service: ColisService = Depends(get_colis_service),
) -> Response:
    service.delete(colis_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{colis_id}/assign",
    response_model=ColisOut,
    summary="Assign a colis to a livreur",
)
def assign_colis(
    colis_id: int,
    payload: AssignRequest,
    _: Utilisateur = Depends(require_roles(RoleUtilisateur.GESTIONNAIRE)),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(service.assign(colis_id, payload.livreur_id))


@router.patch(
    "/{colis_id}/statut",
    response_model=ColisOut,
    summary="Update colis status (manager)",
)
def change_colis_status(
    colis_id: int,
    payload: StatutUpdate,
    _: Utilisateur = Depends(require_roles(RoleUtilisateur.GESTIONNAIRE)),
    service: ColisService = Depends(get_colis_service),
) -> ColisOut:
    return to_colis_out(service.change_status(colis_id, payload.nouveau_statut))
