from typing import Literal
from fastapi import APIRouter,Depends,status, Response

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page,PaginationParams,SortOrder,get_pagination
from app.zones.dependencies import get_zone_service
from app.zones.mapper import to_zone_out,to_zone_page
from app.zones.schemas import ZoneCreate,ZoneOut,ZoneUpdate
from app.zones.service import ZoneService

router = APIRouter(
    prefix="/zones",
    tags=["Zones"],
    responses=ERROR_RESPONSES,
    dependencies=[Depends(require_roles(RoleUtilisateur.GESTIONNAIRE))],
)


@router.post("",response_model=ZoneOut,status_code = status.HTTP_201_CREATED,summary="Cree une zone")
def create_zone(payload:ZoneCreate,service:ZoneService = Depends(get_zone_service)) -> ZoneOut:
    return to_zone_out(service.create(payload))

@router.get("",response_model=Page[ZoneOut],summary="zones lists")
def list_zones(
    pagination:PaginationParams = Depends(get_pagination),
    sort_by:Literal["id","nom","code_postal"] = "id",
    order:SortOrder = SortOrder.ASC,
    service:ZoneService = Depends(get_zone_service),
)-> Page[ZoneOut]:
    zones,total = service.list(pagination,sort_by,order)

    return to_zone_page(zones,total,pagination)

@router.get("/{zone_id}",response_model=ZoneOut,summary="zone details")
def get_zone(zone_id:int,service:ZoneService = Depends(get_zone_service))-> ZoneOut:
    return to_zone_out(service.get(zone_id))

@router.put("/{zone_id}",response_model=ZoneOut,summary="Update a zone")
def update_zone(zone_id:int,payload:ZoneUpdate,service:ZoneService = Depends(get_zone_service),
                ) -> ZoneOut:

    return to_zone_out(service.update(zone_id,payload))

@router.delete("/{zone_id}",status_code = status.HTTP_204_NO_CONTENT,summary = "delete zone")
def delete_zone(
    zone_id:int,service:ZoneService= Depends(get_zone_service)
) -> Response:
    service.delete(zone_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)