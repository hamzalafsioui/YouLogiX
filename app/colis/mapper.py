from collections.abc import Sequence
from datetime import datetime

from app.clients.models import ClientExpediteur
from app.colis.enums import StatutColis
from app.colis.models import Colis
from app.colis.schemas import ColisOut, PersonneResume, PublicColisStatutOut
from app.core.pagination import Page, PaginationParams, build_page
from app.destinataires.models import Destinataire
from app.livreurs.models import Livreur
from app.zones.mapper import to_zone_out


def _to_resume(person: ClientExpediteur | Destinataire | Livreur) -> PersonneResume:
    return PersonneResume(id=person.id, nom=person.nom, prenom=person.prenom)


def to_colis_out(colis: Colis) -> ColisOut:
    return ColisOut(
        id=colis.id,
        description=colis.description,
        poids=float(colis.poids),
        statut=colis.status,
        priorite=colis.priorite,
        ville_destination=colis.ville_destination,
        created_at=colis.created_at,
        zone=to_zone_out(colis.zone),
        client_expediteur=_to_resume(colis.client_expediteur),
        destinataire=_to_resume(colis.destinataire),
        livreur=_to_resume(colis.livreur) if colis.livreur else None,
    )


def to_colis_page(
    items: Sequence[Colis], total: int, params: PaginationParams
) -> Page[ColisOut]:
    return build_page([to_colis_out(c) for c in items], total, params)


def to_public_colis_statut_out(
    statut: StatutColis, derniere_mise_a_jour: datetime, ville_destination: str
) -> PublicColisStatutOut:
    return PublicColisStatutOut(
        statut=statut,
        derniere_mise_a_jour=derniere_mise_a_jour,
        ville_destination=ville_destination,
    )
