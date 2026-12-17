from pydantic import BaseModel,Field
from app.core.schemas import PartialUpdateSchema

class ZoneCreate(BaseModel):
    nom:str = Field(min_length=2,max_length=100,examples=["Casablanca Center"])
    code_postal:str = Field(pattern=r"^\d{5}$",examples=["20000"])

class ZoneUpdate(PartialUpdateSchema):

    nom:str|None = Field(default=None,min_length=2,max_length=100)
    code_postal:str | None = Field(default=None,pattern=r"^\d{5}$")


class ZoneOut(BaseModel):
    id: int
    nom: str
    code_postal: str