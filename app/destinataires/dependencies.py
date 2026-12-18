from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.destinataires.repository import DestinataireRepository
from app.destinataires.service import DestinataireService


def get_destinataire_repository(
    db: Session = Depends(get_db),
) -> DestinataireRepository:
    return DestinataireRepository(db)


def get_destinataire_service(
    repository: DestinataireRepository = Depends(get_destinataire_repository),
) -> DestinataireService:
    return DestinataireService(repository)
