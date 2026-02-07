import uvicorn
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from pymongo.database import Database
from .database import get_db
from .routers import profile

app = FastAPI(
    title="API Gestiune Clienti",
    description="Gestioneaza clientii si biletele lor",
    version="1.0.0",
    root_path="/api/client-manager"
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
app.include_router(profile.router, prefix="/profile", tags=["Profil client"])
@app.get("/", tags=["Root"])
def read_root():
    return {"message" : "Serviciul API Clienti functioneaza"}

@app.get("/test-db", tags=["Testare"])
def test_db_connection(db: Database = Depends(get_db)):
    try:
        db.command("ping")
        return {"status" : "succes", "message" : "Conexiune la MongoDB din API reusita"}
    except Exception as e:
        return {"status": "error", "message": "Eroare la conexiunea cu MongoDB din API"}

if __name__ == "__main__":
    print("Se porneste API Clienti pe http://localhost:8001")
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)