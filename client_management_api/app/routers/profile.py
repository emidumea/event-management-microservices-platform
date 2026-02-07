import os
from typing import List

import httpx
import uuid
from fastapi import APIRouter, Depends, status, HTTPException
from pymongo.database import Database

from client_management_api.app import schemas, crud
from client_management_api.app.database import get_db
from client_management_api.app.service_auth import get_service_token
from client_management_api.app.security import get_current_user


router = APIRouter()


EVENT_API_URL = os.getenv("EVENT_API_URL", "http://localhost:8000/api/event-manager")

def _populate_client_links(client_doc: dict) -> schemas.ClientRead:
    client_schema = schemas.ClientRead.model_validate(client_doc)

    client_id = client_schema.id

    client_schema.links = [
        schemas.Link(
            href=f"/api/client-manager/profile/{client_id}",
            rel="self",
            type="GET"
        ),
        schemas.Link(
            href=f"/api/client-manager/profile/{client_id}",
            rel="edit",
            type="PUT"
        ),
        schemas.Link(
            href=f"/api/client-manager/profile/{client_id}/tickets",
            rel="bilete",
            type="GET"
        ),
    ]
    return client_schema

@router.post("/", response_model=schemas.ClientRead, status_code=status.HTTP_201_CREATED, description="Creeaza un nou profil de client")
def create_profile(client: schemas.ClientCreate, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if client.email != current_user['email']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu poti crea un profil pentru alt email")

    user_id_sql = current_user.get("user_id")
    if user_id_sql is None:
        raise HTTPException(status_code=400, detail="Token invalid: lipseste user_id")

    try:
        db_client = crud.create_client(db=db, client=client, user_id=user_id_sql)
        if db_client is None:
            raise HTTPException(status_code=500, detail="Eroare la crearea clientului")

        return db_client
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

@router.get("/me", response_model=schemas.ClientRead, summary="Obtine profilul clientului curent")
def read_current_profile(db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    email = current_user['email']
    db_client = crud.get_client_by_email(db, email=email)

    if db_client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Profilul de client nu exista")

    return _populate_client_links(db_client)

@router.put("/{client_id}", response_model=schemas.ClientRead, summary="Actualizeaza profilul")
def update_profile(client_id: str, client_update: schemas.ClientUpdate, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_client = crud.get_client_by_id(db=db, client_id=client_id)
    if not db_client:
        raise HTTPException(status_code=404, detail="Profilul nu a fost gasit")

    if current_user['email'] != db_client['email']:
        raise HTTPException(status_code=403, detail="Nu poti modifica profilul altui utilizator")

    updated_client = crud.update_client(db, client_id, client_update)
    if not updated_client:
        raise HTTPException(status_code=500, detail="Eroare la actualizare")

    return _populate_client_links(updated_client)

@router.get("/{client_id}", response_model=schemas.ClientRead, summary="Obtine datele unui client dupa id")
def read_profile(client_id: str, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_client = crud.get_client_by_id(db=db, client_id=client_id)

    if db_client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Clientul cu id-ul {client_id} nu a fost gasit.")

    is_owner_of_profile = current_user['email'] == db_client['email']
    is_privileged = current_user['role'] in ['admin', 'owner']

    if not is_owner_of_profile and not is_privileged:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa vizualizezi acest profil")

    return _populate_client_links(db_client)

@router.get("/by-user/{user_id}", response_model=schemas.ClientRead, summary="Obtine datele unui client dupa user_id")
def read_profile_by_user_id(user_id: str, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_client = crud.get_client_by_user_id(db=db, user_id=user_id)

    if db_client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Clientul cu id-ul {user_id} nu a fost gasit.")

    is_owner_of_profile = current_user['email'] == db_client['email']
    is_privileged = current_user['role'] in ['admin', 'owner']

    if not is_owner_of_profile and not is_privileged:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa vizualizezi acest profil")

    return _populate_client_links(db_client)

@router.post("/{client_id}/tickets", status_code=status.HTTP_201_CREATED, summary="Adauga un bilet la client")
async def add_bilet(client_id: str, request_data: schemas.TicketRequest, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_client = crud.get_client_by_id(db=db, client_id=client_id)
    if not db_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Clientul cu id-ul {client_id} nu a fost gasit.")

    if current_user['email'] != db_client['email']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu poti adauga bilete la alt profil")

    cod_final_bilet = None


    try:
        service_token = get_service_token()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Eroare serviciu autentificare: {str(e)}")

    headers = {"Authorization": f"Bearer {service_token}"}

    user_id_sql = current_user.get("user_id")

    if not user_id_sql:
        user_id_sql = 9999

    payload_event = {
        "id_client" : int(user_id_sql)
    }

    if request_data.eveniment_id:
        payload_event["eveniment_id"] = request_data.eveniment_id
    elif request_data.pachet_id:
        payload_event["pachet_id"] = request_data.pachet_id
    elif request_data.cod_bilet:
        cod_final_bilet = request_data.cod_bilet
    else:
        raise HTTPException(status_code=400, detail="Trebuie furnizat 'eveniment_id', 'pachet_id' sau 'cod_bilet'")

    if not cod_final_bilet:
        cod_final_bilet = str(uuid.uuid4())
        async with httpx.AsyncClient() as client:
            try:
                response = await client.put(f"{EVENT_API_URL}/tickets/{cod_final_bilet}", json=payload_event, headers=headers)

                if response.status_code != 201:
                    raise HTTPException(status_code=response.status_code, detail=f"Eroare achizitie: {response.text}.")

                bilet_creat = response.json()
                cod_final_bilet = bilet_creat["cod"]
            except httpx.RequestError:
                raise HTTPException(status_code=503, detail="Serviciu de evenimente indisponibil")

    crud.add_bilet_to_client(db, client_id, schemas.BiletScurt(cod_bilet=cod_final_bilet))
    return {"message" : f"Bilet adaugat cu succes. Cod: {cod_final_bilet}"}

@router.get("/{client_id}/tickets", response_model=List[schemas.BiletLung], summary="Vezi biletele unui client")
async def read_client_tickets(client_id: str, db: Database = Depends(get_db), current_user: dict = Depends(get_current_user)):
    db_client = crud.get_client_by_id(db=db, client_id=client_id)
    if not db_client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Clientul cu id-ul {client_id} nu a fost gasit.")

    if current_user['email'] != db_client['email'] and current_user['role'] != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Nu ai dreptul sa vezi biletele acestui client")
    bilete_scurte = db_client.get("bilete", [])
    bilete_lungi = []

    async with httpx.AsyncClient() as client:
        for bilet_scurt in bilete_scurte:
            cod = bilet_scurt["cod_bilet"]
            try:
                response = await client.get(f"{EVENT_API_URL}/tickets/{cod}")
                if response.status_code == 200:
                    data_bilet = response.json()

                    nume_entitate = data_bilet.get("detalii_nume", "Nedefinit")
                    locatie = data_bilet.get("detalii_locatie", "Nedefinit")
                    evenimente_incluse = data_bilet.get("detalii_evenimente_incluse")
                    links = data_bilet.get("_links", [])

                    bilete_lungi.append(schemas.BiletLung(
                        cod_bilet=cod,
                        data_achizitie=data_bilet.get("data_achizitie"),
                        nume_entitate=nume_entitate,
                        locatie=locatie,
                        evenimente_incluse=evenimente_incluse,
                        links=links
                    ))
            except httpx.RequestError:
                continue
    return bilete_lungi



