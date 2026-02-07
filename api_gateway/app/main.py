import os

import grpc
from .proto import auth_pb2, auth_pb2_grpc
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from . import schemas

app = FastAPI(title="API Gateway (Auth Proxy)",
              description="HTTP -> GRPC")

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

IDM_GRPC_HOST = os.getenv("IDM_GRPC_HOST", "idm-service:50051")


@app.post("/register", summary="Inregistrare (HTTP -> GRPC)")
def register(user: schemas.UserRegister):
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        req = auth_pb2.RegisterRequest(
            username=user.username,
            password=user.password,
            email=user.email,
            role=user.role
        )

        resp = stub.Register(req)

        if resp.success:
            return {"message" : "User inregistrat cu succes", "details" : resp.message}
        else:
            raise HTTPException(status_code=400, detail=resp.message)
    except grpc.RpcError as e:
        return HTTPException(status_code=503, detail=f"Serviciu IDM indisponibil: {e}")

@app.post("/login", response_model=schemas.TokenResponse, summary="Logare")
def login(creds: schemas.UserLogin):
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        req = auth_pb2.LoginRequest(
            username=creds.username,
            password=creds.password,
        )

        resp = stub.Login(req)
        if resp.token:
            return {
                "token":resp.token,
                "username":creds.username,
                }
        else:
            raise HTTPException(status_code=401, detail=resp.message)

    except grpc.RpcError as e:
        return HTTPException(status_code=503, detail=f"Serviciu IDM indisponibil: {e}")

@app.post("/validate", response_model=schemas.TokenValidationResponse, summary="Validare token")
def validate(data: schemas.TokenRequest):
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        req = auth_pb2.ValidateRequest(token=data.token)
        resp = stub.ValidateToken(req)

        if resp.valid:
            return {"valid":True,
                    "username": resp.username,
                    "role": resp.role,
                    "user_id": resp.user_id,
                    "error": None}
        else:
            raise HTTPException(status_code=401, detail=resp.error)
    except grpc.RpcError as e:
        return HTTPException(status_code=503, detail=f"Serviciu IDM indisponibil: {e}")

@app.post("/logout", summary="Invalidare token")
def logout(data: schemas.TokenRequest):
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        req = auth_pb2.InvalidateRequest(token=data.token)
        resp = stub.InvalidateToken(req)

        if resp.success:
            return {"message" : "Deconectare reusita"}
        else:
            raise HTTPException(status_code=400, detail=resp.error)
    except grpc.RpcError as e:
        return HTTPException(status_code=503, detail=f"Serviciu IDM indisponibil: {e}")
