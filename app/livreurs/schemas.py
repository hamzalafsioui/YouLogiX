from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.core.schemas import PartialUpdateSchema
from app.core.types import Name, PhoneMa
from app.zones.schemas import ZoneOut

Vehicule = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)
]


class LivreurCreate(BaseModel):
    nom: Name = Field(examples=["Alaoui"])
    prenom: Name = Field(examples=["Youssef"])
    telephone: PhoneMa
    vehicule: Vehicule = Field(examples=["Moto"])
    zone_assignee_id: int | None = Field(default=None, gt=0)


class LivreurUpdate(PartialUpdateSchema):
    nullable_fields = {"zone_assignee_id"}  # null = unassign the zone

    nom: Name | None = None
    prenom: Name | None = None
    telephone: PhoneMa | None = None
    vehicule: Vehicule | None = None
    zone_assignee_id: int | None = Field(default=None, gt=0)


class LivreurOut(BaseModel):
    id: int
    nom: str
    prenom: str
    telephone: str
    vehicule: str
    zone_assignee: ZoneOut | None
