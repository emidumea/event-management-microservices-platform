import os
import grpc
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from event_data_management_api.app.proto import auth_pb2, auth_pb2_grpc

security_scheme = HTTPBearer()

IDM_GRPC_HOST = os.getenv("IDM_GRPC_HOST", "localhost:50051")

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security_scheme)):
    token = credentials.credentials

    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        response = stub.ValidateToken(auth_pb2.ValidateRequest(token=token))
    except grpc.RpcError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"Serviciul de autentificare nu raspunde: {e}")

    if not response.valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token invalid sau expirat: {response.error}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "user_id" : response.user_id,
        "username" : response.username,
        "role" : response.role,
        "email" : response.email,
    }