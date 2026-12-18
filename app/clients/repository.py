from collections.abc import Sequence
from typing import Any
from sqlalchemy import exists,func,or_,select
from sqlalchemy.orm import Session

from app.clients.models import ClientExpediteur
from app.colis.models import Colis
from app.core.pagination import SortOrder

SORTABLE_COLUMNS = {
    "id":ClientExpediteur.id,
    "nom": ClientExpediteur.nom,
    "prenom":ClientExpediteur.prenom,
    "email": ClientExpediteur.email
}

class ClientRepository:
    def __init__(self,db:Session) -> None:
        self.db = db

    def get(self,client_id:int) ->ClientExpediteur | None:
        return self.db.get(ClientExpediteur,client_id)


    def get_by_email(self,email:str) ->ClientExpediteur |None:
        return self.db.scalar(select(ClientExpediteur).where(ClientExpediteur.email==email))


    def get_page(self,offset:int,limit:int,sort_by:str,order:SortOrder,q:str|None = None) -> tuple[Sequence[ClientExpediteur],int]:
        filters = []
        if q:
            pattern = f"%{q}%"
            filters.append(or_(
                ClientExpediteur.nom.ilike(pattern),
                ClientExpediteur.prenom.ilike(pattern),
                ClientExpediteur.email.ilike(pattern),
            ))

        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = self.db.scalar(
            select(func.count()).select_from(ClientExpediteur).where(*filters)
        ) or 0

        items = self.db.scalars(
            select(ClientExpediteur)
            .where(*filters)
            .order_by(ordering,ClientExpediteur.id)
            .offset(offset)
            .limit(limit)
        ).all()

        return items,total


    def has_colis(self,clients_id:int)->bool:
        return bool(
            self.db.scalar(select(exists().where(Colis.client_expediteur_id == clients_id)))
        )

    def add(self,client:ClientExpediteur)->ClientExpediteur:
        self.db.add(client)
        self.db.flush()
        return client


    def update(self,client:ClientExpediteur,changes:dict[str,Any]) -> ClientExpediteur:

        for field,value in changes.items():
            setattr(client,field,value)
        self.db.flush()
        return client

    def delete(self,client:ClientExpediteur) -> None:
        self.db.delete(client)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()