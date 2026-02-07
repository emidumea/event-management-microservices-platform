import requests
import grpc
import uuid
import sys

IDM_GRPC_HOST = 'localhost:50051'
EVENT_API_URL = 'http://localhost:8000/api/event-manager'
CLIENT_API_URL = 'http://localhost:8001/api/client-manager'

# IDM_GRPC_HOST = 'idm-service:50051'
# EVENT_API_URL = 'http://event-api:8000/api/event-manager'
# CLIENT_API_URL = 'http://client-api:8001/api/client-manager'

sys.path.append('./idm_service')
from idm_service.app.proto import auth_pb2, auth_pb2_grpc


def get_idm_token(username, password, email, role):
    try:
        channel = grpc.insecure_channel(IDM_GRPC_HOST)
        stub = auth_pb2_grpc.AuthServiceStub(channel)

        print(f"[IDM] Inregistrare user: {username} ({role}...")
        req_req = auth_pb2.RegisterRequest(username=username, password=password, email=email, role=role)
        stub.Register(req_req)

        print(f"[IDM] Login...")
        login_req = auth_pb2.LoginRequest(username=username, password=password)
        resp = stub.Login(login_req)

        if resp.token:
            return resp.token
        else:
            raise Exception(f"Login failed: {resp.error}")

    except Exception as e:
        print(f"Eroare IDM: {e}")
        sys.exit(1)


def run_integration_test():
    print("=== Test ===")

    suffix = str(uuid.uuid4())[:6]

    owner_user = f"owner_{suffix}"
    owner_pass = "pass123"
    owner_email = f"owner_{suffix}@test.com"

    print(f"\n--- Setup owner ---")
    owner_token = get_idm_token(owner_user, owner_pass, owner_email, "owner")
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    print(f"Token owner obtinut.")

    print(f"\n--- Setup client ---")
    client_user = f"client_{suffix}"
    client_pass = "pass123"
    client_email = f"client_{suffix}@test.com"

    client_token = get_idm_token(client_user, client_pass, client_email, "client")
    print(f"TOKEN PENTRU SWAGGER: {client_token}")

    client_headers = {"Authorization": f"Bearer {client_token}"}
    print(f"Token client obtinut.")

    print(f"\n--- Creare eveniment ---")
    event_data = {
        "nume": f"Festival {suffix}",
        "locatie": "Arenele Romane",
        "descriere": "Test Integration",
        "numar_locuri": 100
    }
    resp = requests.post(f"{EVENT_API_URL}/events/", json=event_data, headers=owner_headers)

    if resp.status_code == 201:
        event_id = resp.json()["id"]
        print(f"Eveniment cu id {event_id} creat.")
    else:
        print(f"Eroare creare eveniment: {resp.text}")
        sys.exit(1)

    print(f"\n--- Inregistrare profil client ---")
    profile_data = {
        "email": client_email,
        "nume": "Test",
        "prenume": "User"
    }

    resp = requests.post(f"{CLIENT_API_URL}/profile/", json=profile_data, headers=client_headers)

    if resp.status_code == 201:
        response_json = resp.json()
        print(f"Primit: {response_json}")
        client_profile_id = response_json.get("id") or response_json.get("_id")
        print(f"Profil client cu id {client_profile_id} creat.")
    else:
        print(f"Eroare creare profil client: {resp.text}")
        sys.exit(1)

    # print(f"\n--- Cumparare bilet ---")
    # ticket_req_data = {
    #     "id_client": 123,
    #     "eveniment_id": event_id
    # }
    # resp = requests.put(f"{EVENT_API_URL}/tickets/", json=ticket_req_data, headers=client_headers)
    #
    # if resp.status_code == 201:
    #     ticket_code = resp.json()["cod"]
    #     print(f"Bilet cu cod {ticket_code} cumparat.")
    # else:
    #     print(f"Eroare cumparare bilet: {resp.text}")
    #     sys.exit(1)

    print(f"\n--- Adaugare in Portofel (Client API -> Event API) ---")
    purchase_data = {
        "eveniment_id": event_id,
    }

    resp = requests.post(f"{CLIENT_API_URL}/profile/{client_profile_id}/tickets", json=purchase_data, headers=client_headers)
    if resp.status_code == 201:
        print(f"Bilet adaugat in Mongo.")
    else:
        print(f"Eroare adaugare bilet: {resp.text}")
        sys.exit(1)

    print(f"\n Verificare Detalii")
    resp = requests.get(f"{CLIENT_API_URL}/profile/{client_profile_id}/tickets", headers=client_headers)

    if resp.status_code == 200:
        tickets = resp.json()
        if len(tickets) > 0:
            t = tickets[0]
            print(f"Detalii primite:")
            print(f" - Cod: {t['cod_bilet']}")
            print(f" - Eveniment: {t['nume_entitate']}")
            print(f" - Locatie: {t['locatie']}")

            if "Festival" in t['nume_entitate']:
                print(f"\nTest reusit! sistemul functioneaza complet")
            else:
                print(f"\nTest partial reusit, datele nu coincid")
        else:
            print("Lista de bilete e goala")
    else:
        print(f"Eroare citire bilete: {resp.text}")

if __name__ == "__main__":
    try:
        run_integration_test()
    except KeyboardInterrupt:
        print("\nTest oprit.")