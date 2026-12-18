from collections.abc import Sequence

from app.core.pagination import Page, PaginationParams, build_page
from app.livreurs.models import Livreur
from app.livreurs.schemas import LivreurOut
from app.zones.mapper import to_zone_out


def to_livreur_out(livreur: Livreur) -> LivreurOut:
    return LivreurOut(
        id=livreur.id,
        nom=livreur.nom,
        prenom=livreur.prenom,
        telephone=livreur.telephone,
        vehicule=livreur.vehicule,
        zone_assignee=(
            to_zone_out(livreur.zone_assignee) if livreur.zone_assignee else None
        ),
    )


def to_livreur_page(
    items: Sequence[Livreur], total: int, params: PaginationParams
) -> Page[LivreurOut]:
    return build_page([to_livreur_out(item) for item in items], total, params)
