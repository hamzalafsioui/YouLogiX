from pydantic import BaseModel,Field

from app.core.schemas import PartialUpdateSchema
from app.core.types import Address, Email, Name, PhoneMa

class ClientCreate(BaseModel):
    nom:Name = Field(examples=["lafsioui"])
    prenom:Name = Field(examples=["hamza"])
    email: Email = Field(examples=["hamza.lafsioui@gmail.com"])
    telephone: PhoneMa
    adresse: Address = Field(examples=["12 rue Korssi, Ouled Teima"])

class ClientUpdate(PartialUpdateSchema):
    nom: Name | None = None
    prenom: Name | None = None
    email: Email | None = None
    telephone: PhoneMa | None = None
    adresse: Address | None = None

class ClientOut(BaseModel):
    id: int
    nom: str
    prenom: str
    email: str
    telephone: str
    adresse: str

