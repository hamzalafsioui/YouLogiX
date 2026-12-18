from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.historique.repository import HistoriqueRepository
from app.historique.service import HistoriqueService


def get_historique_repository(db: Session = Depends(get_db)) -> HistoriqueRepository:
    return HistoriqueRepository(db)


def get_historique_service(
    repository: HistoriqueRepository = Depends(get_historique_repository),
) -> HistoriqueService:
    return HistoriqueService(repository)
