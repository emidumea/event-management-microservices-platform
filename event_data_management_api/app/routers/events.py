from typing import List, Optional

from fastapi import APIRouter, status, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from event_data_management_api.app import schemas, models, crud
from event_data_management_api.app.database import get_db
from event_data_management_api.app.security import get_current_user

router = APIRouter()

def _populate_event_links(db_event: models.Eveniment) -> schemas.EvenimentRead:
    event_schema = schemas.EvenimentRead.model_validate(db_event)

    event_schema.links = [
        schemas.Link(
            href=f"/api/event-manager/events/{db_event.id}",
            rel="self",
            type="GET"
        ),

        schemas.Link(
            href="/api/event-manager/events",
            rel="parent",
            type="GET"
        ),

        schemas.Link(
            href=f"/api/event-manager/events/{db_event.id}/tickets",
            rel="tickets",
            type="GET"
        ),

        schemas.Link(
            href=f"/api/event-manager/events/{db_event.id}/event-packets",
            rel="event_packets",
            type="GET"
        ),

        schemas.Link(
            href=f"/api/event-manager/events/{db_event.id}",
            rel="delete",
            type="DELETE"
        ),

        schemas.Link(
            href=f"/api/event-manager/events/{db_event.id}",
            rel="edit",
            type="PUT"
        )
    ]

    return event_schema

def _populate_ticket_links_for_event(db_bilet: models.Bilet) -> schemas.BiletRead:
    bilet_schema = schemas.BiletRead.model_validate(db_bilet)

    bilet_schema.links = [
        schemas.Link(href=f"/api/event-manager/tickets/{db_bilet.cod}",
                     rel="self",
                     type="GET")
    ]

    if db_bilet.id_client:
        bilet_schema.links.append(schemas.Link(
            href=f"/api/client-manager/profile/by-user/{db_bilet.id_client}",
            rel="buyer",
            type="GET"
        ))

    return bilet_schema

def _populate_packet_links_for_event(db_pachet: models.Pachet) -> schemas.PachetRead:
    pachet_schema = schemas.PachetRead.model_validate(db_pachet)
    pachet_schema.links = [
        schemas.Link(href=f"/api/event-manager/event-packets/{db_pachet.id}", rel="self", type="GET"),
        schemas.Link(href=f"/api/event-manager/event-packets/{db_pachet.id}/tickets", rel="tickets", type="GET")
    ]

    return pachet_schema
@router.post("/", response_model=schemas.EvenimentRead, status_code=status.HTTP_201_CREATED, summary="Creeaza un eveniment nou")
def create_event(event: schemas.EvenimentCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa creezi evenimente")

    owner_id = current_user["user_id"]

    db_event = crud.create_event(db=db, event=event, owner_id=owner_id)

    return _populate_event_links(db_event)

@router.get("/", response_model=List[schemas.EvenimentRead], summary="Listeaza evenimente")
def read_events(page: int = Query(1, ge=1), items_per_page: int = Query(100, ge=1, le=200),
                name: Optional[str] = Query(None, description="Cauta dupa nume"),
                location: Optional[str] = Query(None, description="Filtreaza dupa locatie"), db: Session = Depends(get_db)):
    """pb 3 rutele 1 si 3:
        /api/event-manager/events?location=...
        /api/event-manager/events?name=...
    """
    events = crud.get_events(db, page=page, items_per_page=items_per_page, name=name, location=location)
    return [_populate_event_links(db_event) for db_event in events]

@router.get("/{event_id}", response_model=schemas.EvenimentRead, summary="Cauta eveniment dupa ID")
def read_event(event_id: int, db: Session = Depends(get_db)):
    """ pb2 ruta 1 -> /api/event-manager/events/{id}"""
    db_event = crud.get_event(db, event_id=event_id)

    if db_event is None:
        raise HTTPException(status_code=404, detail=f"Evenimentul cu id-ul {event_id} nu a fost gasit")

    return _populate_event_links(db_event)


@router.get("/{event_id}/event-packets", response_model=List[schemas.PachetRead], summary="Afiseaza pachetele care contin acest eveniment")
def read_packets_for_event(event_id: int, page: int = Query(1, ge=1, description="Numarul paginii"),
                           items_per_page: int = Query(100, ge=1, le=200, alias="items_per_page", description="Numarul de elemente pe pagina"),
                           db: Session = Depends(get_db)):
    """ pb2 ruta 3 -> /api/event-manager/events/{id}/event-packets"""
    db_event = crud.get_event(db, event_id=event_id)

    if db_event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Evenimentul cu id-ul {event_id} nu a fost gasit")

    pachete = crud.get_pachete_for_event(db, event_id=event_id, page=page, items_per_page=items_per_page)

    return [_populate_packet_links_for_event(p) for p in pachete]


@router.get("/{event_id}/tickets", response_model=List[schemas.BiletRead], summary="Afiseaza bilete vandute pentru un eveniment")
def read_tickets_for_event(event_id: int, page: int = Query(1, ge=1, description="Numarul paginii"),
                           items_per_page: int = Query(100, ge=1, le=200, alias="items_per_page", description="Numarul de elemente pe pagina"),
                           db: Session = Depends(get_db)):
    """ pb2 ruta 6 -> /api/event-manager/events/{id}/tickets"""
    db_event = crud.get_event(db, event_id=event_id)

    if db_event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"Evenimentul cu id-ul {event_id} nu a fost gasit")

    bilete = crud.get_bilete_for_event(db, event_id=event_id, page=page, items_per_page=items_per_page)

    return [_populate_ticket_links_for_event(b) for b in bilete]


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Sterge un eveniment")
def delete_event(event_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa stergi evenimente")

    db_event = crud.get_event(db, event_id=event_id)
    if not db_event:
        raise HTTPException(status_code=404, detail="Evenimentul nu a fost gasit")

    if current_user["role"] == "owner" and db_event.id_owner != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Nu poti sterge evenimente care nu iti apartin")

    try:
        count_bilete = db.query(models.Bilet).filter(models.Bilet.eveniment_id == event_id).count()
        if count_bilete > 0:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f'Nu poti sterge evenimentul {db_event.nume} deoarece are deja {count_bilete} bilete vandute.')
    except HTTPException:
        raise
    except Exception as e:
        print(f"Eroare la verificarea biletelor evenimentului: {e}")
        raise HTTPException(status_code=500, detail="Eroare server: Nu putem verifica datele pentru stergere.")

    crud.delete_event(db, event_id=event_id)
    return None


@router.put("/{event_id}", response_model=schemas.EvenimentRead, summary="Modifica un eveniment")
def update_event(event_id: int, event_update: schemas.EvenimentCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa modifici evenimente")

    db_event = crud.get_event(db, event_id=event_id)
    if not db_event:
        raise HTTPException(status_code=404, detail="Evenimentul nu a fost gasit")

    if current_user["role"] == "owner" and db_event.id_owner != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Nu poti modifica evenimente care nu iti apartin")

    if event_update.numar_locuri is not None:
        count_bilete = db.query(models.Bilet).filter(models.Bilet.eveniment_id == event_id).count()

        if event_update.numar_locuri < count_bilete:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"Nu poti reduce numarul de locuri la {event_update.numar_locuri} deoarece s-au vandut deja {count_bilete} bilete.")

    updated_event = crud.update_event(db, event_id, event_update)
    return _populate_event_links(updated_event)