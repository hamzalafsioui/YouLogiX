from typing import Literal
from fastapi import APIRouter,Depends,Query,Response,status

from app.auth.dependencies import require_roles
from app.auth.enums import RoleUtilisateur
from app.clients.dependencies import get_client_service
from app.clients.mapper import to_client_out,to_client_page
from app.clients.schemas import ClientCreate,ClientOut,ClientUpdate
from app.clients.service import ClientService
from app.core.exceptions import ERROR_RESPONSES
from app.core.pagination import Page,PaginationParams,SortOrder,get_pagination

router = APIRouter(
    prefix="/clients",
    tags=["Client Expediteurs"],
    responses=ERROR_RESPONSES,
    dependencies=[Depends(require_roles(RoleUtilisateur.GESTIONNAIRE))],
)


@router.post("",response_model=ClientOut,status_code=status.HTTP_201_CREATED,summary="Create Client")
def create_client(payload:ClientCreate,service:ClientService=Depends(get_client_service))->ClientOut:
    return to_client_out(service.create(payload))


@router.get("",response_model=Page[ClientOut],summary="client list")
def list_clients(
    pagination:PaginationParams=Depends(get_pagination),
    sort_by:Literal["id","nom","prenom","email"] = "id",
    order:SortOrder = SortOrder.ASC,
    q:str|None = Query(None,min_length=2,description="Recherche nom, prenom ou email"),
    service:ClientService = Depends(get_client_service),
                 )-> Page[ClientOut]:
    clients,total = service.list(pagination,sort_by,order,q)
    return to_client_page(clients,total,pagination)



@router.get("/{client_id}", response_model=ClientOut, summary="Client Detail")
def get_client(
    client_id: int, service: ClientService = Depends(get_client_service)
) -> ClientOut:
    return to_client_out(service.get(client_id))


@router.put("/{client_id}", response_model=ClientOut, summary="Update Client")
def update_client(
    client_id: int,
    payload: ClientUpdate,
    service: ClientService = Depends(get_client_service),
) -> ClientOut:
    return to_client_out(service.update(client_id, payload))


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Delete Client")
def delete_client(
    client_id: int, service: ClientService = Depends(get_client_service)
) -> Response:
    service.delete(client_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
