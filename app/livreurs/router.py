from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page, PaginationParams, SortOrder, get_pagination
from app.livreurs.dependencies import get_livreur_service
from app.livreurs.mapper import to_livreur_out, to_livreur_page
from app.livreurs.schemas import LivreurCreate, LivreurOut, LivreurUpdate
from app.livreurs.service import LivreurService

router = APIRouter(
    prefix="/livreurs",
    tags=["Livreurs"],
    responses=ERROR_RESPONSES,
    dependencies=[Depends(require_roles(RoleUtilisateur.GESTIONNAIRE))],
)


@router.post(
    "",
    response_model=LivreurOut,
    status_code=status.HTTP_201_CREATED,
    summary="Creer un livreur",
)
def create_livreur(
    payload: LivreurCreate, service: LivreurService = Depends(get_livreur_service)
) -> LivreurOut:
    return to_livreur_out(service.create(payload))


@router.get("", response_model=Page[LivreurOut], summary="Lister les livreurs")
def list_livreurs(
    pagination: PaginationParams = Depends(get_pagination),
    sort_by: Literal["id", "nom", "prenom"] = "id",
    order: SortOrder = SortOrder.ASC,
    q: str | None = Query(None, min_length=2, description="Recherche nom ou prenom"),
    zone_id: int | None = Query(None, gt=0, description="Filtrer par zone assignee"),
    service: LivreurService = Depends(get_livreur_service),
) -> Page[LivreurOut]:
    items, total = service.list(pagination, sort_by, order, q, zone_id)
    return to_livreur_page(items, total, pagination)


@router.get("/{livreur_id}", response_model=LivreurOut, summary="Detail d'un livreur")
def get_livreur(
    livreur_id: int, service: LivreurService = Depends(get_livreur_service)
) -> LivreurOut:
    return to_livreur_out(service.get(livreur_id))


@router.put("/{livreur_id}", response_model=LivreurOut, summary="Modifier un livreur")
def update_livreur(
    livreur_id: int,
    payload: LivreurUpdate,
    service: LivreurService = Depends(get_livreur_service),
) -> LivreurOut:
    return to_livreur_out(service.update(livreur_id, payload))


@router.delete(
    "/{livreur_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un livreur",
)
def delete_livreur(
    livreur_id: int, service: LivreurService = Depends(get_livreur_service)
) -> Response:
    service.delete(livreur_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
