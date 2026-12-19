from collections.abc import Sequence

from app.clients.models import ClientExpediteur
from app.clients.schemas import ClientOut
from app.core.pagination import Page,PaginationParams,build_page

def to_client_out(client:ClientExpediteur) -> ClientOut:
    return ClientOut(
        id=client.id,
        nom=client.nom,
        prenom=client.prenom,
        email=client.email,
        telephone=client.telephone,
        adresse=client.address,
    )


def to_client_page(
        clients:Sequence[ClientExpediteur],total:int,params:PaginationParams
) -> Page[ClientOut]:
    return build_page([to_client_out(c) for c in clients],total,params)