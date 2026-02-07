from typing import List, Optional

from fastapi import APIRouter, status, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from event_data_management_api.app import schemas, models, crud
from event_data_management_api.app.database import get_db
from event_data_management_api.app.security import get_current_user

router = APIRouter()

def _populate_pachet_links(db_pachet: models.Pachet) -> schemas.PachetRead:
    pachet_schema = schemas.PachetRead.model_validate(db_pachet)

    pachet_schema.links = [
        schemas.Link(
            href=f"/api/event-manager/event-packets/{db_pachet.id}",
            rel="self",
            type="GET"
        ),

        schemas.Link(
            href="/api/event-manager/event-packets",
            rel="parent",
            type="GET"
        ),

        schemas.Link(
            href=f"/api/event-manager/event-packets/{db_pachet.id}/events",
            rel="events",
            type="GET"
        ),
        schemas.Link(
            href=f"/api/event-manager/event-packets/{db_pachet.id}/tickets",
            rel="tickets",
            type="GET"
        ),
        schemas.Link(
            href=f"/api/event-manager/event-packets/{db_pachet.id}",
            rel="edit",
            type="PUT"
        ),
        schemas.Link(
            href=f"/api/event-manager/event-packets/{db_pachet.id}",
            rel="delete",
            type="DELETE"
        )
    ]

    return pachet_schema

def _populate_ticket_links_for_packet(db_bilet: models.Bilet) -> schemas.BiletRead:
    bilet_schema = schemas.BiletRead.model_validate(db_bilet)

    bilet_schema.links = [
        schemas.Link(href=f"/api/event-manager/tickets/{db_bilet.cod}", rel="self", type="GET"),
        schemas.Link(href="/api/event-manager/tickets", rel="parent", type="GET"),
        schemas.Link(href=f"/api/event-manager/event-packets/{db_bilet.pachet_id}", rel="packet", type="GET")
    ]

    if db_bilet.id_client:
        bilet_schema.links.append(schemas.Link(
            href=f"/api/client-manager/profile/by-user/{db_bilet.id_client}",
            rel="buyer",
            type="GET"
        ))

    return bilet_schema

@router.post("/", response_model=schemas.PachetRead, status_code=status.HTTP_201_CREATED, summary="Creeaza un pachet nou de evenimente")
def create_pachet(pachet: schemas.PachetCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa creezi pachete")

    owner_id = current_user["user_id"]
    try:
        db_pachet = crud.create_pachet(db=db, pachet=pachet, owner_id=owner_id)
        return _populate_pachet_links(db_pachet)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.get("/", response_model=List[schemas.PachetRead], summary="Listeaza pachete")
def read_pachete(page: int = Query(1, ge=1, description="Numarul paginii"),
                 items_per_page: int = Query(100, ge=1, le=200, alias="items_per_page",description="Numarul de elemente pe pagina"),
                 type_descriere: Optional[str] = Query(None, alias="type", description="Cautare filtrata"),
                 available_tickets: Optional[int] = Query(None, ge=0, description="Filtreaza dupa numarul minim de bilete"),
                 db: Session = Depends(get_db)):
    """pb 3 rutele 2, 4, 5:
            /api/event-manager/event-packets?page=...&items_per_page=...
            /api/event-manager/event-packets?available_tickets=...
            /api/event-manager/event-packets?type=...
    """
    pachete = crud.get_pachete(db, page=page, items_per_page=items_per_page, type_descriere=type_descriere, available_tickets=available_tickets)
    return [_populate_pachet_links(db_pachet) for db_pachet in pachete]


@router.get("/{pachet_id}", response_model=schemas.PachetRead, summary="Obtine un pachet dupa ID")
def read_pachet(pachet_id: int, db: Session = Depends(get_db)):
    """ pb 2 ruta 2: /api/event-manager/event-packets/{id} """
    db_pachet = crud.get_pachet(db, pachet_id=pachet_id)

    if db_pachet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Pachetul cu id-ul {pachet_id} nu a fost gasit.")

    return _populate_pachet_links(db_pachet)


@router.get("/{pachet_id}/events", response_model=List[schemas.EvenimentRead], summary="Afiseaza evenimentele dintr-un pachet")
def read_events_for_pachet(pachet_id: int, db: Session = Depends(get_db)):
    """pb2 ruta 4 -> /api/event-manager/event-packets/{id}/events """
    db_pachet = crud.get_pachet(db, pachet_id=pachet_id)
    if db_pachet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Pachetul cu id-ul {pachet_id} nu a fost gasit.")

    events_with_links = []
    for db_event in db_pachet.evenimente:
        event_schema = schemas.EvenimentRead.model_validate(db_event)
        event_schema.links = [
            schemas.Link(href=f"/api/event-manager/events/{db_event.id}", rel="self", type="GET"),
            schemas.Link(href="/api/event-manager/events", rel="parent", type="GET")
        ]
        events_with_links.append(event_schema)

    return events_with_links


@router.get("/{pachet_id}/tickets", response_model=List[schemas.BiletRead], summary="Afiseaza biletele vandute pentru un pachet")
def read_tickets_for_pachet(pachet_id: int, page: int = Query(1, ge=1, description="Numarul paginii"),
                            items_per_page: int = Query(100, ge=1, le=200, alias="items_per_page", description="Numarul de elemente pe pagina"),
                            db: Session = Depends(get_db)):
    """pb2 ruta 7 -> /api/event-manager/event-packets/{id}/tickets """
    db_pachet = crud.get_pachet(db, pachet_id=pachet_id)
    if db_pachet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Pachetul cu id-ul {pachet_id} nu a fost gasit.")

    bilete = crud.get_bilete_for_pachet(db, pachet_id=pachet_id, page=page, items_per_page=items_per_page)

    return [_populate_ticket_links_for_packet(b) for b in bilete]


@router.delete("/{pachet_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Sterge un pachet")
def delete_pachet(pachet_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa stergi pachete")

    db_pachet = crud.get_pachet(db, pachet_id)
    if not db_pachet:
        raise HTTPException(status_code=404, detail="Pachetul nu a fost gasit")

    if current_user["role"] == "owner" and db_pachet.id_owner != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Nu poti sterge pachete care nu iti apartin")

    try:
        count_bilete = db.query(models.Bilet).filter(models.Bilet.pachet_id == pachet_id).count()
        if count_bilete > 0:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f"Nu poti sterge pachetul '{db_pachet.nume}' deoarece are deja {count_bilete} bilete vandute.")
    except HTTPException:
        raise
    except Exception as e:
        print(f"Eroare verificare pachet: {e}")
        raise HTTPException(status_code=500, detail="Eroare server: Nu putem verifica datele pentru stergere.")

    crud.delete_pachet(db, pachet_id)
    return None

@router.put("/{pachet_id}", response_model=schemas.PachetRead, summary="Modifica un pachet")
def update_pachet(pachet_id: int, pachet_update: schemas.PachetCreate, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if current_user["role"] != "owner" and current_user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa modifici pachete")

    db_pachet = crud.get_pachet(db, pachet_id)
    if not db_pachet:
        raise HTTPException(status_code=404, detail="Pachetul nu a fost gasit")

    if current_user["role"] == "owner" and db_pachet.id_owner != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Nu poti modifica pachete care nu iti apartin")

    if pachet_update.numar_locuri is not None:
        count_bilete = db.query(models.Bilet).filter(models.Bilet.pachet_id == pachet_id).count()
        if pachet_update.numar_locuri < count_bilete:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                                detail=f"Nu poti reduce numarul de locuri la {pachet_update.numar_locuri} deoarece s-au vandut deja {count_bilete} pachete.")

    try:
        updated_pachet = crud.update_pachet(db, pachet_id, pachet_update)
        return _populate_pachet_links(updated_pachet)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))