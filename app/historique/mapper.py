from collections.abc import Sequence

from app.core.pagination import Page, PaginationParams, build_page
from app.historique.models import HistoriqueStatut
from app.historique.schemas import HistoriqueOut


def to_historique_out(entry: HistoriqueStatut) -> HistoriqueOut:
    return HistoriqueOut(
        id=entry.id,
        colis_id=entry.colis_id,
        ancien_statut=entry.ancien_statut,
        nouveau_statut=entry.nouveau_statut,
        timestamp=entry.timestamp,
        livreur_id=entry.livreur_id,
    )


def to_historique_page(
    items: Sequence[HistoriqueStatut], total: int, params: PaginationParams
) -> Page[HistoriqueOut]:
    return build_page([to_historique_out(i) for i in items], total, params)
