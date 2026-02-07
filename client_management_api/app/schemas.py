from pydantic import BaseModel, ConfigDict, model_validator, EmailStr, Field
from typing import Optional, List, Dict
from datetime import datetime

class Link(BaseModel):
    href: str
    rel: str
    type: str


class BiletScurt(BaseModel):
    cod_bilet: str

class BiletLung(BaseModel):
    cod_bilet: str
    nume_entitate: str # nume eveniment / pachet
    locatie: Optional[str] = None
    evenimente_incluse: Optional[list[str]] = None

    data_achizitie: datetime
    links: List[Link] = Field([], alias="_links")

class TicketRequest(BaseModel):
    cod_bilet: Optional[str] = None
    eveniment_id: Optional[int] = None
    pachet_id: Optional[int] = None

class ClientBase(BaseModel):
    email: EmailStr
    nume: str = Field(..., min_length=1, max_length=100, description="Numele de familie")
    prenume: str = Field(..., min_length=1, max_length=100, description="Prenumele")
    social_media: Optional[Dict[str, str]] = None

    model_config = ConfigDict(extra="ignore")

class ClientCreate(ClientBase):
    pass


class ClientUpdate(BaseModel):
    nume: Optional[str] = Field(None, min_length=1, max_length=100)
    prenume: Optional[str] = Field(None, min_length=1, max_length=100)
    social_media: Optional[Dict[str, str]] = None

    model_config = ConfigDict(extra="ignore")


class ClientRead(ClientBase):
    id: str = Field(..., alias="_id")

    bilete: List[BiletScurt] = []
    links: List[Link] = Field([], alias="_links")

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ------ pt gateway ------
class UserRegister(BaseModel):
    username: str
    password: str
    email: EmailStr



