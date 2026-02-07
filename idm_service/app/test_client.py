import grpc
import uuid
from proto import auth_pb2, auth_pb2_grpc

def run_tests():
    print("--- Test IDM gRPC ---\n")
    try:
        channel = grpc.insecure_channel('localhost:50051')
        stub = auth_pb2_grpc.AuthServiceStub(channel)
        grpc.channel_ready_future(channel).result(timeout=5)
        print("Conexiune reusita!\n")
    except Exception as e:
        print(f"Nu ma pot conecta la server\nEroare: {e}")
        return

    random_id = str(uuid.uuid4())[:8]
    TEST_USER = f"user_{random_id}"
    TEST_PASS = f"pass_{random_id}"
    TEST_EMAIL = f"user_{random_id}@test.com"
    TEST_ROLE = "client"

    print(f"\n--- Date de test generate: {TEST_USER} / {TEST_EMAIL} ---")
    print("\n--- 1. Testare REGISTER ---")

    try:
        req = auth_pb2.RegisterRequest(
            username=TEST_USER,
            password=TEST_PASS,
            email=TEST_EMAIL,
            role=TEST_ROLE
        )

        resp = stub.Register(req)

        if resp.success:
            print(f" Register OK: {resp.message}")
        else:
            print(f" Register Esuat: {resp.message}")
            return
    except grpc.RpcError as e:
        print(f"Eroare gRPC la Register: {e}")
        return


    print("\n--- 3. Testare LOGIN ---")
    token = ""

    try:
        req = auth_pb2.LoginRequest(username=TEST_USER, password=TEST_PASS)
        resp = stub.Login(req)
        if resp.token:
            print(f"Login reusit! Token: {resp.token[:15]}...")
            token = resp.token
        else:
            print(f"Login esuat: {resp.error}")
            return
    except grpc.RpcError as e:
        print(f"Eroare: {e}")
        return

    # 2. validate
    print("\n--- 4. Testare VALIDATE (Token Valid) ---")
    try:
        req = auth_pb2.ValidateRequest(token=token)
        resp = stub.ValidateToken(req)

        if resp.valid:
            print(f"Validate OK! User: {resp.username}, role: {resp.role}")
        else:
            print(f"Validate Esuat: {resp.error}")
            return
    except grpc.RpcError as e:
        print(f"Token invalid: {resp.error}")
        return




    # print("\n--- 5. Testare INVALIDATE (Logout) ---")
    # try:
    #     req = auth_pb2.InvalidateRequest(token=token)
    #     resp = stub.InvalidateToken(req)
    #
    #     if resp.success:
    #         print(f"    Invalidate/Logout efecutat cu succes")
    #     else:
    #         print(f"    Logout esuat: {resp.error}")
    #         return
    # except grpc.RpcError as e:
    #     print(f"Eroare gRPC la invalidate: {e}")
    #     return

    print("\n--- 6. Testare VALIDATE (Token Invalidat) ---")
    try:
        req = auth_pb2.ValidateRequest(token=token)
        resp = stub.ValidateToken(req)

        if not resp.valid:
            print("Token respins corect")
            print(f"Motiv: {resp.error}")

            if "invalidat" in resp.error or "Logout" in resp.error:
                print("Este in blacklist")
            else:
                print("Alt motiv")
        else:
            print("Token-ul este inca valid dupa Logout!")
            return

    except grpc.RpcError as e:
        print(f"Eroare gRPC la Validate final: {e}")
        return

    print("\n\n TOATE TESTELE AU TRECUT CU SUCCES!\n")
    
if __name__ == '__main__':
    run_tests()

