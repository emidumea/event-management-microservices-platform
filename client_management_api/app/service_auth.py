from fastapi import HTTPException

import grpc
import os
from client_management_api.app.proto import auth_pb2_grpc, auth_pb2

SERVICE_USER = os.getenv("SERVICE_USERNAME", "clients_service")
SERVICE_PASSWORD = os.getenv("SERVICE_PASSWORD", "super_secret_service_pass")

IDM_GRPC_HOST = os.getenv("IDM_GRPC_HOST", "localhost:50051")

def get_service_token() -> str:
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        login_req = auth_pb2.LoginRequest(username=SERVICE_USER, password=SERVICE_PASSWORD)
        response = stub.Login(login_req)

        if not response.token:
            raise Exception(f"Login failed for service: {response.error}")

        return response.token
    except Exception as e:
        print(f"Eroare Service Auth: {e}")
        raise HTTPException(status_code=500, detail="Eroare sistem autentificare")


