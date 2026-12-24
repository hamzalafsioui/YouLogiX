from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page, PaginationParams, SortOrder, get_pagination
from app.destinataires.dependencies import get_destinataire_service
from app.destinataires.mapper import to_destinataire_out, to_destinataire_page
from app.destinataires.schemas import (
    DestinataireCreate,
    DestinataireOut,
    DestinataireUpdate,
)
from app.destinataires.service import DestinataireService

router = APIRouter(
    prefix="/destinataires",
    tags=["Destinataires"],
    responses=ERROR_RESPONSES,
    dependencies=[Depends(require_roles(RoleUtilisateur.GESTIONNAIRE))],
)


@router.post(
    "",
    response_model=DestinataireOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un destinataire",
)
def create_destinataire(
    payload: DestinataireCreate,
    service: DestinataireService = Depends(get_destinataire_service),
) -> DestinataireOut:
    return to_destinataire_out(service.create(payload))


@router.get(
    "", response_model=Page[DestinataireOut], summary="Lister les destinataires"
)
def list_destinataires(
    pagination: PaginationParams = Depends(get_pagination),
    sort_by: Literal["id", "nom", "prenom"] = "id",
    order: SortOrder = SortOrder.ASC,
    q: str | None = Query(
        None, min_length=2, description="Recherche nom, prénom ou téléphone"
    ),
    service: DestinataireService = Depends(get_destinataire_service),
) -> Page[DestinataireOut]:
    items, total = service.list(pagination, sort_by, order, q)
    return to_destinataire_page(items, total, pagination)


@router.get(
    "/{destinataire_id}",
    response_model=DestinataireOut,
    summary="Détail d'un destinataire",
)
def get_destinataire(
    destinataire_id: int,
    service: DestinataireService = Depends(get_destinataire_service),
) -> DestinataireOut:
    return to_destinataire_out(service.get(destinataire_id))


@router.put(
    "/{destinataire_id}",
    response_model=DestinataireOut,
    summary="Modifier un destinataire",
)
def update_destinataire(
    destinataire_id: int,
    payload: DestinataireUpdate,
    service: DestinataireService = Depends(get_destinataire_service),
) -> DestinataireOut:
    return to_destinataire_out(service.update(destinataire_id, payload))


@router.delete(
    "/{destinataire_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un destinataire",
)
def delete_destinataire(
    destinataire_id: int,
    service: DestinataireService = Depends(get_destinataire_service),
) -> Response:
    service.delete(destinataire_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
