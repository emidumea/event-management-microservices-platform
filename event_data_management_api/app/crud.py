import uuid

from sqlalchemy.orm import Session
from sqlalchemy import func
from event_data_management_api.app import schemas, models
from typing import List, Optional


# ------- Evenimente -------

def get_event(db: Session, event_id: int) -> Optional[models.Eveniment]:
    return db.query(models.Eveniment).filter(models.Eveniment.id == event_id).first()

def get_events(db: Session, page: int = 1, items_per_page: int = 100, name: Optional[str] = None, location: Optional[str] = None) -> List[
    models.Eveniment]:
    skip = (page - 1) * items_per_page
    query = db.query(models.Eveniment)

    if name:
        query = query.filter(models.Eveniment.nume.ilike(f'%{name}%'))
    if location:
        query = query.filter(models.Eveniment.locatie.ilike(f'%{location}%'))
    return query.offset(skip).limit(items_per_page).all()

def get_pachete_for_event(db: Session, event_id: int, page: int = 1, items_per_page = 100) -> List[models.Pachet]:
    skip = (page - 1) * items_per_page
    return db.query(models.Pachet).join(models.pachete_evenimente_association).filter(
        models.pachete_evenimente_association.c.eveniment_id == event_id).offset(skip).limit(items_per_page).all()

def create_event(db: Session, event: schemas.EvenimentCreate, owner_id: int) -> models.Eveniment:
    db_event = models.Eveniment(**event.model_dump(), id_owner=owner_id)

    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

def delete_event(db: Session, event_id: int):
    db_event = db.query(models.Eveniment).filter(models.Eveniment.id == event_id).first()
    if db_event:
        db.delete(db_event)
        db.commit()

def update_event(db: Session, event_id: int, event_update: schemas.EvenimentCreate) -> Optional[models.Eveniment]:
    db_event = get_event(db, event_id)
    if not db_event:
        return None

    update_data = event_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_event, key, value)

    db.commit()
    db.refresh(db_event)
    return db_event

# ------- Pachete -------


def get_pachet(db: Session, pachet_id: int) -> Optional[models.Pachet]:
    return db.query(models.Pachet).filter(models.Pachet.id == pachet_id).first()


def get_pachete(db: Session, page: int = 0, items_per_page: int = 100, type_descriere: Optional[str] = None,
                available_tickets: Optional[str] = None) -> List[
    models.Pachet]:
    skip = (page - 1) * items_per_page

    query = db.query(models.Pachet)

    total_in_db = query.count()
    print(f"[DEBUG CRUD] Total pachete in DB inainte de filtrare: {total_in_db}")

    if type_descriere:
        print(f"[DEBUG CRUD] Filtrare dupa descriere: {type_descriere}")
        query = query.filter(models.Pachet.descriere.ilike(f"%{type_descriere}%"))

    if available_tickets is not None:
        try:
            if isinstance(available_tickets, str) and not available_tickets.strip():
                print("[DEBUG CRUD] available_tickets e string gol, ignoram filtrul.")
            else:
                min_tickets = int(available_tickets)
                print(f"[DEBUG CRUD] Filtrare dupa available_tickets >= {min_tickets}")
                query = query.filter(models.Pachet.numar_locuri >= min_tickets)
        except ValueError:
            print(f"[DEBUG CRUD] Valoare invalida pentru available_tickets: {available_tickets}, ignoram filtrul.")
            pass

    query = query.offset(skip).limit(items_per_page)

    results = query.all()
    print(f"[DEBUG CRUD] Returnam {len(results)} pachete.")
    return results


def create_pachet(db: Session, pachet: schemas.PachetCreate, owner_id: int) -> models.Pachet:
    id_uri_evenimente = pachet.id_uri_evenimente

    pachet_data = pachet.model_dump(exclude={"id_uri_evenimente"})
    db_pachet = models.Pachet(**pachet_data, id_owner=owner_id)

    if db_pachet.numar_locuri is None:
        raise ValueError("Pachetul nu poate fi creat fara numarul de locuri setat.")

    if id_uri_evenimente:
        evenimente = db.query(models.Eveniment).filter(models.Eveniment.id.in_(id_uri_evenimente)).all()

        if len(evenimente) != len(id_uri_evenimente):
            raise ValueError("Exista ID-uri de evenimente invalide.")

        min_locuri_evenimente = float('inf')
        for e in evenimente:
            if e.numar_locuri is None:
                raise ValueError(f"Evenimentul {e.nume} cu id-ul {e.id} nu are numarul de locuri setat")
            min_locuri_evenimente=min(min_locuri_evenimente, e.numar_locuri)

        if db_pachet.numar_locuri > min_locuri_evenimente:
            raise ValueError(f"Numarul de locuri al pachetului ({db_pachet.numar_locuri}) "
                             f"depaseste numarul minimul locurilor evenimentelor ({min_locuri_evenimente})")

        db_pachet.evenimente = evenimente

    db.add(db_pachet)
    db.commit()
    db.refresh(db_pachet)
    return db_pachet

def update_pachet(db: Session, pachet_id: int, pachet_update: schemas.PachetCreate) -> Optional[models.Pachet]:
    db_pachet = get_pachet(db, pachet_id)
    if not db_pachet:
        return None

    if pachet_update.id_uri_evenimente is not None:
        new_event_ids = pachet_update.id_uri_evenimente
        new_events = db.query(models.Eveniment).filter(models.Eveniment.id.in_(new_event_ids)).all()

        if len(new_events) != len(new_event_ids):
            raise ValueError("Unul sau mai multe ID-uri de evenimente sunt invalide.")

        min_locuri_ev = float('inf')
        for ev in new_events:
            if ev.numar_locuri is None:
                raise ValueError(f"Evenimentul {ev.nume} nu are locuri setate.")
            min_locuri_ev = min(min_locuri_ev, ev.numar_locuri)

        if min_locuri_ev == float('inf'):
            pass
        else:
            target_locuri = pachet_update.numar_locuri if pachet_update.numar_locuri is not None else db_pachet.numar_locuri

            if target_locuri > min_locuri_ev:
                raise ValueError(f"Numarul de locuri al pachetului '{target_locuri}' depaseste capacitatea celui mai mic eveniment inclus '{min_locuri_ev}'.")

        db_pachet.evenimente = new_events

    update_data = pachet_update.model_dump(exclude={"id_uri_evenimente"}, exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_pachet, key, value)

    db.commit()
    db.refresh(db_pachet)
    return db_pachet

def delete_pachet(db: Session, pachet_id: int):
    db_pachet = get_pachet(db, pachet_id)
    if db_pachet:
        db.delete(db_pachet)
        db.commit()


# ------- Bilete -------


def get_bilet_by_cod(db: Session, cod_bilet: str) -> Optional[models.Bilet]:
    return db.query(models.Bilet).filter(models.Bilet.cod == cod_bilet).first()

def get_bilete(db: Session, skip: int = 0, limit: int = 100) -> List[models.Bilet]:
    return db.query(models.Bilet).offset(skip).limit(limit).all()

def create_bilet(db: Session, bilet: schemas.BiletCreate, cod_bilet: str = None) -> models.Bilet:
    target_item = None
    is_pachet = False

    if bilet.eveniment_id:
        target_item = get_event(db, bilet.eveniment_id)
        if not target_item:
            raise ValueError("Evenimentul specificat nu exista")

        is_pachet = False
    elif bilet.pachet_id:
        target_item = get_pachet(db, bilet.pachet_id)
        if not target_item:
            raise ValueError("Pachetul specificat nu exista")

        is_pachet = True

    if target_item.numar_locuri is None or target_item.numar_locuri <= 0:
        raise ValueError(f"Nu mai sunt locuri disponibile la '{target_item.nume}'")

    if is_pachet and target_item.evenimente:
        for ev in target_item.evenimente:
            if ev.numar_locuri <= 0:
                raise ValueError(f"Evenimentul '{ev.nume}' inclus in pachet este Sold Out.")


    if cod_bilet:
        cod_bilet_unic = cod_bilet
    else:
        cod_bilet_unic = str(uuid.uuid4())

    db_bilet = models.Bilet(**bilet.model_dump(), cod=cod_bilet_unic)
    db.add(db_bilet)

    target_item.numar_locuri -= 1
    if is_pachet and target_item.evenimente:
        for ev in target_item.evenimente:
            ev.numar_locuri -= 1

    db.commit()
    db.refresh(db_bilet)
    return db_bilet

def delete_bilet(db: Session, cod_bilet: str) -> Optional[models.Bilet]:
    db_bilet = get_bilet_by_cod(db, cod_bilet)
    if db_bilet:

        if db_bilet.eveniment_id:
            eveniment = get_event(db, db_bilet.eveniment_id)
            if eveniment and eveniment.numar_locuri is not None:
                eveniment.numar_locuri += 1

        elif db_bilet.pachet_id:
            pachet = get_pachet(db, db_bilet.pachet_id)
            if pachet and pachet.numar_locuri is not None:
                pachet.numar_locuri += 1

                if pachet.evenimente:
                    for ev in pachet.evenimente:
                        if ev.numar_locuri is not None:
                            ev.numar_locuri += 1


        db.delete(db_bilet)
        db.commit()
    return db_bilet


def get_bilete_for_event(db: Session, event_id: int, page: int = 1, items_per_page: int = 100) -> List[models.Bilet]:
    skip = (page - 1) * items_per_page
    return db.query(models.Bilet).filter(models.Bilet.eveniment_id == event_id).offset(skip).limit(items_per_page).all()

def get_bilete_for_pachet(db: Session, pachet_id: int, page: int = 1, items_per_page: int = 100) -> List[models.Bilet]:
    skip = (page - 1) * items_per_page
    return db.query(models.Bilet).filter(models.Bilet.pachet_id == pachet_id).offset(skip).limit(items_per_page).all()