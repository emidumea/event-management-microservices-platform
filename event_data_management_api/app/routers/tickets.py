from typing import List
from fastapi import APIRouter, status, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from event_data_management_api.app import schemas, models, crud
from event_data_management_api.app.database import get_db
from event_data_management_api.app.security import get_current_user

router = APIRouter()

def _populate_bilet_links(db_bilet: models.Bilet) -> schemas.BiletRead:
    bilet_schema = schemas.BiletRead.model_validate(db_bilet)


    if db_bilet.eveniment:
        bilet_schema.detalii_nume = f"Eveniment: {db_bilet.eveniment.nume}"
        bilet_schema.detalii_locatie = db_bilet.eveniment.locatie

        bilet_schema.links.append(schemas.Link(
            href=f"/api/event-manager/events/{db_bilet.eveniment_id}",
            rel="event",
            type="GET"
        ))
    elif db_bilet.pachet:
        bilet_schema.detalii_nume = f"Pachet: {db_bilet.pachet.nume}"
        bilet_schema.detalii_locatie = db_bilet.pachet.locatie

        nume_evenimente = [e.nume for e in db_bilet.pachet.evenimente]
        bilet_schema.detalii_evenimente_incluse = nume_evenimente
        bilet_schema.links.append(schemas.Link(
            href=f"/api/event-manager/event-packets/{db_bilet.pachet_id}",
            rel="packet",
            type="GET"
        ))

    bilet_schema.links.extend([
        schemas.Link(
            href=f"/api/event-manager/tickets/{db_bilet.cod}",
            rel="self",
            type="GET"
        ),
        schemas.Link(
            href=f"/api/event-manager/tickets",
            rel="parent",
            type="GET"
        ),
        schemas.Link(
            href=f"/api/event-manager/tickets/{db_bilet.cod}",
            rel="refund",
            type="DELETE"
        )
    ])

    if db_bilet.id_client:
        bilet_schema.links.append(schemas.Link(
            href=f"/api/client-manager/profile/by-user/{db_bilet.id_client}",
            rel="buyer",
            type="GET"
        ))
    return bilet_schema

@router.put("/{cod}", response_model=schemas.BiletRead, status_code=status.HTTP_201_CREATED, summary="Creeaza (vinde) un bilet nou")
def create_bilet(cod: str, bilet: schemas.BiletCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):

    if current_user["role"] != "service":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acces interzis")

    existing_bilet = crud.get_bilet_by_cod(db, cod)
    if existing_bilet:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Un bilet cu acest cod exista deja.")

    try:
        db_bilet = crud.create_bilet(db=db, bilet=bilet, cod_bilet=cod)
        return _populate_bilet_links(db_bilet)
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err))

@router.get("/", response_model=List[schemas.BiletRead], summary="Afiseaza biletele vandute")
def read_bilete(page: int = Query(1, ge=1, description="Numarul paginii"),
                items_per_page: int = Query(100, ge=1, le=200, alias="items_per_page", description="Numarul de elemente pe pagina"),
                db: Session = Depends(get_db)):
    bilete = crud.get_bilete(db=db, skip=page, limit=items_per_page)
    return [_populate_bilet_links(db_bilet) for db_bilet in bilete]

""" pb2 ruta 5: /api/event-manager/tickets/{cod} """
@router.get("/{cod}", response_model=schemas.BiletRead, summary="Afiseaza un bilet dupa cod")
def read_bilet_by_cod(cod: str, db: Session = Depends(get_db)):
    db_bilet = crud.get_bilet_by_cod(db, cod_bilet=cod)
    if db_bilet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Biletul cu codul {cod} nu a fost gasit")

    return _populate_bilet_links(db_bilet)

@router.delete("/{cod}", response_model=schemas.BiletRead, summary="Invalideaza un bilet dupa cod")
def delete_bilet(cod: str, db: Session = Depends(get_db)):
    db_bilet = crud.delete_bilet(db, cod_bilet=cod)

    if db_bilet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Biletul cu codul {cod} nu a fost gasit")

    return _populate_bilet_links(db_bilet)
