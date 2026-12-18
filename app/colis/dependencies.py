from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.clients.dependencies import get_client_repository
from app.clients.repository import ClientRepository
from app.colis.enums import PrioriteColis, StatutColis
from app.colis.filters import ColisFilters
from app.colis.repository import ColisRepository
from app.colis.service import ColisService
from app.core.database import get_db
from app.destinataires.dependencies import get_destinataire_repository
from app.destinataires.repository import DestinataireRepository
from app.historique.dependencies import get_historique_repository
from app.historique.repository import HistoriqueRepository
from app.livreurs.dependencies import get_livreur_repository
from app.livreurs.repository import LivreurRepository
from app.zones.dependencies import get_zone_repository
from app.zones.repository import ZoneRepository


def get_colis_repository(db: Session = Depends(get_db)) -> ColisRepository:
    return ColisRepository(db)


def get_colis_service(
    repository: ColisRepository = Depends(get_colis_repository),
    historique_repository: HistoriqueRepository = Depends(get_historique_repository),
    client_repository: ClientRepository = Depends(get_client_repository),
    destinataire_repository: DestinataireRepository = Depends(
        get_destinataire_repository
    ),
    zone_repository: ZoneRepository = Depends(get_zone_repository),
    livreur_repository: LivreurRepository = Depends(get_livreur_repository),
) -> ColisService:
    return ColisService(
        repository,
        historique_repository,
        client_repository,
        destinataire_repository,
        zone_repository,
        livreur_repository,
    )


def get_colis_filters(
    statut: StatutColis | None = Query(None, description="Filter by status"),
    priorite: PrioriteColis | None = Query(None, description="Filter by priority"),
    zone_id: int | None = Query(None, gt=0, description="Filter by zone"),
    ville: str | None = Query(
        None,
        min_length=2,
        description="Destination city (exact match, case-insensitive)",
    ),
    livreur_id: int | None = Query(None, gt=0, description="Filter by livreur"),
    client_expediteur_id: int | None = Query(
        None, gt=0, description="Filter by sender client"
    ),
    destinataire_id: int | None = Query(
        None, gt=0, description="Filter by recipient"
    ),
    q: str | None = Query(None, min_length=2, description="Search in description"),
) -> ColisFilters:
    return ColisFilters(
        statut=statut,
        priorite=priorite,
        zone_id=zone_id,
        ville=ville,
        livreur_id=livreur_id,
        client_expediteur_id=client_expediteur_id,
        destinataire_id=destinataire_id,
        q=q,
    )
