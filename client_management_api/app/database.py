import os
import urllib

from pymongo import MongoClient
from pymongo.database import Database
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), '..', '..', '.env')
load_dotenv(dotenv_path=env_path)

MONGO_CLIENTI_USER = os.getenv('MONGO_CLIENTI_USER')
MONGO_CLIENTI_PASSWORD = os.getenv('MONGO_CLIENTI_PASSWORD')
MONGO_CLIENTI_DB = os.getenv('MONGO_CLIENTI_DB')
DB_HOST = os.getenv("DB_HOST", "localhost")

if not all ([MONGO_CLIENTI_USER, MONGO_CLIENTI_PASSWORD, MONGO_CLIENTI_DB]):
    raise ValueError("Variabilele de mediu pentru baza de date clienti MongoDB nu sunt setate corespunzator")




MONGO_DB_URL = f"mongodb://{MONGO_CLIENTI_USER}:{MONGO_CLIENTI_PASSWORD}@{DB_HOST}:27017/?authSource={MONGO_CLIENTI_DB}"

client = MongoClient(MONGO_DB_URL)

try:
    db = client[MONGO_CLIENTI_DB]
    db.command("ping")
    print(f"Conectat cu succes la MongoDB. Baza de date: {MONGO_CLIENTI_DB}")
except Exception as e:
    print(f"Eroare la conectarea la MongoDB: {e}")
    raise

def get_db() -> Database:
    yield db