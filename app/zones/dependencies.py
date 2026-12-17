from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.zones.repository import ZoneRepository
from app.zones.service import ZoneService

def get_zone_repository(db:Session = Depends(get_db)) -> ZoneRepository:
    return ZoneRepository(db)

def get_zone_service(
        repository:ZoneRepository = Depends(get_zone_repository)
) -> ZoneService:
    
    return ZoneService(repository)