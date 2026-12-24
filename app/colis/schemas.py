from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.colis.enums import PrioriteColis, StatutColis
from app.core.schemas import PartialUpdateSchema
from app.core.types import Name
from app.zones.schemas import ZoneOut

Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)
]
Poids = Annotated[
    Decimal, Field(gt=0, max_digits=10, decimal_places=2, examples=[2.5])
]


class ColisCreate(BaseModel):
    description: Description = Field(examples=["Mobile phone"])
    poids: Poids
    priorite: PrioriteColis = PrioriteColis.NORMAL
    ville_destination: Name = Field(examples=["Rabat"])
    client_expediteur_id: int = Field(gt=0)
    destinataire_id: int = Field(gt=0)
    zone_id: int = Field(gt=0)


class ColisUpdate(PartialUpdateSchema):
    """The status is NOT editable here: use PATCH /colis/{id}/statut."""

    description: Description | None = None
    poids: Poids | None = None
    priorite: PrioriteColis | None = None
    ville_destination: Name | None = None
    destinataire_id: int | None = Field(default=None, gt=0)
    zone_id: int | None = Field(default=None, gt=0)


class AssignRequest(BaseModel):
    livreur_id: int = Field(gt=0)


class StatutUpdate(BaseModel):
    nouveau_statut: StatutColis


class PersonneResume(BaseModel):
    id: int
    nom: str
    prenom: str


class ColisOut(BaseModel):
    id: int
    description: str
    poids: float
    statut: StatutColis
    priorite: PrioriteColis
    ville_destination: str
    created_at: datetime
    zone: ZoneOut
    client_expediteur: PersonneResume
    destinataire: PersonneResume
    livreur: PersonneResume | None


class PublicColisStatutOut(BaseModel):
    statut: StatutColis
    derniere_mise_a_jour: datetime
    ville_destination: str
