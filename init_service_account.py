import grpc
import sys
import os
from dotenv import load_dotenv

load_dotenv()


IDM_GRPC_HOST = 'localhost:50051'
SERVICE_USER = os.getenv("SERVICE_USERNAME", "clients_service")
SERVICE_PASS = os.getenv("SERVICE_PASSWORD", "super_secret_service_pass")
SERVICE_EMAIL = "service@internal.com"
SERVICE_ROLE = "service"

sys.path.append('./idm_service')
from idm_service.app.proto import auth_pb2, auth_pb2_grpc


def create_service_account():
    print(f"--- Creare Cont de Serviciu ---")

    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        print(f"1. Trimit cerere Register pentru user: {SERVICE_USER}...")
        req = auth_pb2.RegisterRequest(
            username=SERVICE_USER,
            password=SERVICE_PASS,
            email=SERVICE_EMAIL,
            role=SERVICE_ROLE
        )
        resp = stub.Register(req)

        if resp.success:
            print(f" Contul '{SERVICE_USER}' a fost creat!")
        else:
            print(f"Raspuns IDM: {resp.message}")
            if "existent" in resp.message:
                print("Exista deja contul de serviciu")

        print(f"2. Testez Login pentru '{SERVICE_USER}'...")
        login_req = auth_pb2.LoginRequest(username=SERVICE_USER, password=SERVICE_PASS)
        login_resp = stub.Login(login_req)

        if login_resp.token:
            print(f"Login reusit!")
        else:
            print(f"Login esuat! Motiv: {login_resp.error}")
            print("Verifica daca coincide parola cu cea din .env")

    except Exception as e:
        print(f"Eroare de conexiune: {e}")
        print("Asigura-te ca serverul IDM ruleaza")


if __name__ == "__main__":
    create_service_account()