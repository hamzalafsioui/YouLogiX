from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.auth.enums import RoleUtilisateur
from app.core.types import Address, Email, Name, PhoneMa

Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class RegisterClientRequest(BaseModel):
    nom: Name = Field(examples=["Lafsioui"])
    prenom: Name = Field(examples=["Hamza"])
    email: Email = Field(examples=["hamza.lafsioui@example.com"])
    telephone: PhoneMa
    adresse: Address = Field(examples=["12 rue Hassan II, Casablanca"])
    mot_de_passe: Password = Field(examples=["StrongPass123!"])


class LoginRequest(BaseModel):
    email: Email = Field(examples=["hamza.lafsioui@example.com"])
    mot_de_passe: str = Field(min_length=1, max_length=128, examples=["StrongPass123!"])


class LivreurAccountCreate(BaseModel):
    email: Email = Field(examples=["youssef.livreur@youexpress.ma"])
    mot_de_passe: Password = Field(examples=["StrongPass123!"])
    livreur_id: int = Field(gt=0)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    role: RoleUtilisateur
    actif: bool
    created_at: datetime
    client_expediteur_id: int | None
    livreur_id: int | None
