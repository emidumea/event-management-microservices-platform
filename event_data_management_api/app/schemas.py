from pydantic import BaseModel, root_validator, ConfigDict, model_validator, Field
from typing import Optional, List
from datetime import datetime

class Link(BaseModel):
    href: str
    rel: str
    type: str

class StatusResponse(BaseModel):
    db_connection: str
    event_count: int

class EvenimentBase(BaseModel):
    nume: str = Field(..., min_length=2, max_length=100, description="Numele evenimentului")
    locatie: Optional[str] = Field(None, max_length=150, description="Locatie")
    descriere: Optional[str] = Field(None, max_length=500, description="Descriere")
    numar_locuri: Optional[int] = Field(None, ge=0, le=1000000, description="Numar locuri")

class EvenimentCreate(EvenimentBase):
    pass

class EvenimentRead(EvenimentBase):
    id: int
    id_owner: int
    links: List[Link] = Field([], alias="_links")

    model_config = ConfigDict(from_attributes=True)

# ------ Pachete ------
class PachetBase(BaseModel):
    nume: str = Field(..., min_length=2, max_length=100, description="Numele pachet")
    locatie: Optional[str] = Field(None, max_length=150, description="Locatie")
    descriere: Optional[str] = Field(None, max_length=500, description="Descriere")
    numar_locuri: Optional[int] = Field(None, ge=0, le=1000000, description="Numar locuri")

class PachetCreate(PachetBase):
    id_uri_evenimente: List[int] = []

class PachetRead(PachetBase):
    id: int
    id_owner: int

    evenimente:List[EvenimentRead] = []
    links:List[Link] = Field([], alias="_links")

    model_config = ConfigDict(from_attributes=True)

# ------ Bilete ------

class BiletBase(BaseModel):
    id_client: int
    eveniment_id: Optional[int] = None
    pachet_id: Optional[int] = None

class BiletCreate(BiletBase):
    @model_validator(mode='after')
    def check_target_is_set(self) -> 'BiletCreate':
        if self.eveniment_id is not None and self.pachet_id is not None:
            raise ValueError("Biletul nu poate fi si pentru eveniment si pentru un pachet de evenimente simultan.")

        if self.eveniment_id is None and self.pachet_id is None:
            raise ValueError("Biletul trebuie sa aiba un eveniment_id SAU un pachet_id.")

        return self

class BiletRead(BiletBase):
    cod: str
    data_achizitie: datetime
    links: List[Link] = Field([], alias="_links")
    detalii_nume: Optional[str] = None
    detalii_locatie: Optional[str] = None
    detalii_evenimente_incluse: Optional[List[str]] = None # daca face parte dintr-un pachet
    model_config = ConfigDict(from_attributes=True)