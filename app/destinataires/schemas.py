from pydantic import BaseModel, Field

from app.core.schemas import PartialUpdateSchema
from app.core.types import Address, Email, Name, PhoneMa


class DestinataireCreate(BaseModel):
    nom: Name = Field(examples=["Bennani"])
    prenom: Name = Field(examples=["Salma"])
    email: Email | None = None
    telephone: PhoneMa
    adresse: Address = Field(examples=["5 avenue Mohammed 6, Rabat"])


class DestinataireUpdate(PartialUpdateSchema):
    nullable_fields = {"email"}

    nom: Name | None = None
    prenom: Name | None = None
    email: Email | None = None
    telephone: PhoneMa | None = None
    adresse: Address | None = None


class DestinataireOut(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str | None
    telephone: str
    adresse: str
