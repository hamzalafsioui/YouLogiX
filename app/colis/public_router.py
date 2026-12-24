from fastapi import APIRouter, Depends

from app.colis.dependencies import get_colis_service
from app.colis.mapper import to_public_colis_statut_out
from app.colis.schemas import PublicColisStatutOut
from app.colis.service import ColisService
from app.core.exceptions import ERROR_RESPONSES

router = APIRouter(
    prefix="/public/colis",
    tags=["Public Tracking"],
    responses={404: ERROR_RESPONSES[404]},
)


@router.get(
    "/{colis_id}/statut",
    response_model=PublicColisStatutOut,
    summary="Track parcel status publicly without authentication",
)
def get_public_colis_status(
    colis_id: int, service: ColisService = Depends(get_colis_service)
) -> PublicColisStatutOut:
    statut, derniere_mise_a_jour, ville_destination = service.get_public_status(
        colis_id
    )
    return to_public_colis_statut_out(
        statut, derniere_mise_a_jour, ville_destination
    )
