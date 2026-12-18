from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.livreurs.repository import LivreurRepository
from app.livreurs.service import LivreurService
from app.zones.dependencies import get_zone_repository
from app.zones.repository import ZoneRepository


def get_livreur_repository(db: Session = Depends(get_db)) -> LivreurRepository:
    return LivreurRepository(db)


def get_livreur_service(
    repository: LivreurRepository = Depends(get_livreur_repository),
    zone_repository: ZoneRepository = Depends(get_zone_repository),
) -> LivreurService:
    return LivreurService(repository, zone_repository)
