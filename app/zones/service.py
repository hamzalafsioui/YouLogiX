import logging
from collections.abc import Sequence

from app.core.exceptions import(
    AlreadyExistsException,
    NotFoundException,
    ResourceInUseException,
)

from app.core.pagination import PaginationParams,SortOrder
from app.zones.models import Zone
from app.zones.repository import ZoneRepository
from app.zones.schemas import ZoneCreate,ZoneUpdate

logger = logging.getLogger(__name__)

class ZoneService:
    def __init__(self,repository:ZoneRepository) -> None:
        self.repository = repository

    def create(self,data:ZoneCreate) -> Zone:
        self._ensure_nom_available(data.nom)
        zone = self.repository.add(Zone(nom = data.nom,code_postal = data.code_postal))
        self.repository.commit()
        logger.info("Zone Created id=%s nom=%s",zone.id,zone.nom)

        return zone

    def get(self,zone_id:int) -> Zone:
        zone = self.repository.get(zone_id)
        if zone is None:
            raise NotFoundException(f"Zone {zone_id} Introuvable")
        return zone

    def list(self,params:PaginationParams,sort_by:str,order:SortOrder)-> tuple[Sequence[Zone],int]:

        return self.repository.get_page(offset=params.offset,limit=params.size,sort_by=sort_by,order=order)

    def update(self,zone_id:int,data:ZoneUpdate)-> Zone:
        zone = self.get(zone_id)
        changes = data.model_dump(exclude_unset=True)
        new_nom = changes.get("nom")
        if new_nom is not None and new_nom != zone.nom:
            self._ensure_nom_available(new_nom)
        self.repository.update(zone,changes)
        self.repository.commit()
        logger.info("Zone Updated id=%s champs=%s",zone.id,list(changes))

        return zone


    def delete(self,zone_id:int) -> None:
        zone = self.get(zone_id)
        if self.repository.has_colis(zone_id):
            raise ResourceInUseException(f" la zone {zone_id} contient des colis et ne peut pas etre supprime")
        self.repository.delete(zone)
        self.repository.commit()
        logger.info("zone id=%s deleted",zone_id)

    def _ensure_nom_available(self,nom:str)->None:
        if self.repository.get_by_nom(nom) is not None:
            raise AlreadyExistsException(f"une zone nommee '{nom}' exists deja")
        