import os
from fastapi import FastAPI, Depends, status, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import *

from . import models
from .database import get_db
from .routers import events, packets, tickets

DB_USER = os.getenv("MARIADB_USER", "user")
DB_PASSWORD = os.getenv("MARIADB_PASSWORD", "pass")
DB_HOST = os.getenv("MARIADB_HOST", "localhost")
DB_PORT = os.getenv("MARIADB_PORT", "3306")
DB_NAME = os.getenv("MARIADB_DATABASE", "pos")

DB_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DB_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

try:
    models.Base.metadata.create_all(bind=engine)
except Exception as e:
    print(f"A aparut o eroare la conectarea sau crearea tabelelor: {e}")

API_PREFIX = "/api/event-manager"
app = FastAPI(
    title="Event Management API",
    description="Serviciu web pentru gestionarea evenimentelor, pachetelor si biletelor.",
    version="1.0.0",
    root_path=API_PREFIX
)

origins = [
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(events.router, prefix="/events", tags=["Evenimente"])
app.include_router(packets.router, prefix="/event-packets", tags=["Pachete"])
app.include_router(tickets.router, prefix="/tickets", tags=["Bilete"])

@app.get("/", tags=["Root"], summary="Endpoint radacina al API-ului")
def root():
    return {"mesaj": "API-ul de gestiune a evenimentelor functioneaza!"}



@app.get("/test-db-orm")
def test_db_orm(db: Session = Depends(get_db)):
    try:
        count = db.query(models.Eveniment).count()
        return {"db_connection" : "success", "event_count": count}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Eroare la conexiunea ORM cu baza de date: {e}")


