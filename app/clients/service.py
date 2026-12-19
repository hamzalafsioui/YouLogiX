import logging
from collections.abc import Sequence

from app.clients.models import ClientExpediteur
from app.clients.repository import ClientRepository
from app.clients.schemas import ClientCreate,ClientUpdate
from app.core.exceptions import (AlreadyExistsException,NotFoundException,ResourceInUseException)

from app.core.pagination import PaginationParams,SortOrder

logger = logging.getLogger(__name__)
class ClientService:
    def __init__(self,repository:ClientRepository) -> None:
        self.repository = repository

    def create(self,data:ClientCreate) -> ClientExpediteur:
        self._ensure_email_available(data.email)
        payload = data.model_dump()
        payload["address"] = payload.pop("adresse")
        client = self.repository.add(ClientExpediteur(**payload))
        self.repository.commit()
        logger.info("ClientExpediteur created id=%s email=%s",client.id,client.email)
        return client

    def get(self,client_id:int) -> ClientExpediteur:
        client = self.repository.get(client_id)
        if client is None:
            raise NotFoundException(f"Client Expediteur {client_id} introuvable")
        return client

    def list(self,params:PaginationParams,sort_by:str,order:SortOrder,q:str|None) -> tuple[Sequence[ClientExpediteur],int]:

        return self.repository.get_page(offset=params.offset,limit=params.size,sort_by=sort_by,order=order,q=q)

    def update(self,client_id:int,data:ClientUpdate) -> ClientExpediteur:
        client = self.get(client_id)
        changes = data.model_dump(exclude_unset=True)
        new_email = changes.get("email")
        if new_email is not None and new_email != client.email:
            self._ensure_email_available(new_email)
        if "adresse" in changes:
            changes["address"] = changes.pop("adresse")

        self.repository.update(client,changes)
        self.repository.commit()
        logger.info("Client expediteur updated id=%s field=%s",client_id,list(changes))
        return client

    def delete(self,client_id:int) -> None:
        client = self.get(client_id)
        if self.repository.has_colis(client_id):
            raise ResourceInUseException (f"Client {client_id} have a colis and does not delete")

        self.repository.delete(client)
        self.repository.commit()
        logger.info("Client Expediteur Deleted id=%s",client_id)


    def _ensure_email_available(self,email:str)->None:
        if self.repository.get_by_email(email) is not None:
            raise AlreadyExistsException(f"Client with email {email} already exists")

