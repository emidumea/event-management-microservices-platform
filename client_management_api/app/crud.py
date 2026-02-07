from typing import Optional
from pymongo.database import Database
from . import schemas
from bson import ObjectId, errors

from .database import client
from .schemas import ClientRead


def get_client_by_id(db: Database, client_id: str) -> Optional[dict]:
    try:
        object_to_find = ObjectId(client_id)
    except errors.InvalidId:
        return None

    client_doc = db["clienti"].find_one({"_id": object_to_find})

    if client_doc:
        client_doc["_id"] = str(client_doc["_id"])

    return client_doc

def get_client_by_user_id(db: Database, user_id: str) -> Optional[dict]:
    user_id_str = str(user_id)
    client_doc = db["clienti"].find_one({"user_id": user_id_str})

    if client_doc:
        client_doc["_id"] = str(client_doc["_id"])

    return client_doc

def get_client_by_email(db: Database, email: str):

    client_doc = db["clienti"].find_one({"email": email})
    if client_doc:
        client_doc["_id"] = str(client_doc["_id"])
    return client_doc


def create_client(db: Database, client: schemas.ClientCreate, user_id: str) -> Optional[dict]:
    existing_client = db["clienti"].find_one({"email": client.email})

    if existing_client:
        raise ValueError(f"Exista deja un client cu emailul {client.email}.")

    client_data = client.model_dump()
    client_data["user_id"] = str(user_id)
    client_data["bilete"] = []
    result = db["clienti"].insert_one(client_data)

    new_client_doc = db["clienti"].find_one({"_id": result.inserted_id})
    if new_client_doc:
        new_client_doc["_id"] = str(new_client_doc["_id"])


    return new_client_doc

def add_bilet_to_client(db: Database, client_id: str, bilet: schemas.BiletScurt) -> bool:
    try:
        oid = ObjectId(client_id)
    except errors.InvalidId:
        return False

    result = db["clienti"].update_one({"_id": oid}, {"$push": {"bilete" : bilet.model_dump()}})
    return result.modified_count > 0 or result.matched_count > 0


def update_client(db: Database, client_id: str, update_data: schemas.ClientUpdate) -> dict:
    data = update_data.model_dump(exclude_unset=True)
    if not data:
        return None

    result = db["clienti"].update_one(
        {"_id": ObjectId(client_id)},
        {"$set": data}
    )

    if result.matched_count == 0:
        return None

    return get_client_by_id(db, client_id)
