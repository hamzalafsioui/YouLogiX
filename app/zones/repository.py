from collections.abc import Sequence
from typing import Any

from sqlalchemy import exists,func,select
from sqlalchemy.orm import Session

from app.colis.models import Colis
from app.core.pagination import SortOrder
from app.zones.models import Zone

SORTABLE_COLUMNS = {
    "id":Zone.id,
    "nom":Zone.nom,
    "code_postal":Zone.code_postal,
}

class ZoneRepository:
    def __init__(self,db:Session):
        self.db = db

    def get(self,zone_id:int) -> Zone | None:
        return self.db.get(Zone,zone_id)

    
    def get_by_nom(self,nom:str) -> Zone | None:
        return self.db.scalar(select(Zone).where(Zone.nom==nom))

    def get_page(
            self,offset:int,limit:int,sort_by:str,order:SortOrder
    ) -> tuple[Sequence[Zone],int]:
        column = SORTABLE_COLUMNS[sort_by]
        ordering = column.asc() if order == SortOrder.ASC else column.desc()
        total = self.db.scaler(select(func.count()).select_from(Zone)) or 0
        items = self.db.scalars(
            select(Zone).order_by(ordering,Zone.id).offset(offset).limit(limit)
        ).all()

        return items,total

    def has_colis(self,zone_id:int)-> bool:
        return bool(self.db.scalar(select(exists().where(Colis.zone_id == zone_id))))

    def add(self,zone:Zone) -> Zone:
        self.db.add(zone)
        self.db.flush()
        return zone

    def update(self,zone:Zone,changes:dict[str,Any]) -> Zone:
        for field,value in changes.items():
            setattr(zone,field,value)

        self.db.flush()
        return zone


    def delete(self, zone: Zone) -> None:
        self.db.delete(zone)
        self.db.flush()

    def commit(self) -> None:
        self.db.commit()

    
    