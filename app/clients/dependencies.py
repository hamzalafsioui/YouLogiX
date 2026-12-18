from fastapi import Depends
from sqlalchemy.orm import Session

from app.clients.repository import ClientRepository
from app.clients.service import ClientService
from app.core.database import get_db

def get_client_repository(db:Session = Depends(get_db))-> ClientRepository:
    return ClientRepository(db)

def get_client_service(repository:ClientRepository=Depends(get_client_repository),)->ClientService:
    return ClientService(repository)