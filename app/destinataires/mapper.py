from collections.abc import Sequence

from app.core.pagination import Page, PaginationParams, build_page
from app.destinataires.models import Destinataire
from app.destinataires.schemas import DestinataireOut


def to_destinataire_out(dest: Destinataire) -> DestinataireOut:
    return DestinataireOut(
        id=dest.id,
        nom=dest.nom,
        prenom=dest.prenom,
        email=dest.email,
        telephone=dest.telephone,
        adresse=dest.adresse,
    )


def to_destinataire_page(
    items: Sequence[Destinataire], total: int, params: PaginationParams
) -> Page[DestinataireOut]:
    return build_page([to_destinataire_out(item) for item in items], total, params)
