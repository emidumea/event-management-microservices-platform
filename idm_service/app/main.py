import grpc
from dotenv import load_dotenv
import os
import uuid
import datetime
import jwt
import time
from passlib.context import CryptContext
from . import models
from .database import SessionLocal, engine

from .proto import auth_pb2
from .proto import auth_pb2_grpc
from concurrent import futures

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "secret")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ISSUER = "idm_service_pos"

SERVICE_USER = os.getenv("SERVICE_USERNAME", "clients_service")
SERVICE_PASS = os.getenv("SERVICE_PASSWORD", "super_secret_service_pass")
SERVICE_EMAIL = "service@internal.com"
SERVICE_ROLE = "service"


pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
models.Base.metadata.create_all(bind=engine)

class AuthService(auth_pb2_grpc.AuthServiceServicer):
    def __init__(self):
        pass

    def get_db(self):
        return SessionLocal()

    def Register(self, request, context):
        db = self.get_db()
        try:
            if db.query(models.User).filter(models.User.username == request.username).first():
                return auth_pb2.RegisterResponse(success=False, message="Username deja existent")

            hashed_pw = pwd_context.hash(request.password)

            new_user = models.User(
                username=request.username,
                password_hash=hashed_pw,
                email=request.email,
                role=request.role,
            )

            db.add(new_user)
            db.commit()
            return auth_pb2.RegisterResponse(success=True, message="User creat cu succes")
        except Exception as e:
            return auth_pb2.RegisterResponse(success=False, message=str(e))
        finally:
            db.close()

    def Login(self, request, context):
        db = self.get_db()
        try:
            user = db.query(models.User).filter(models.User.username == request.username).first()

            if not user or not pwd_context.verify(request.password, user.password_hash):
                return auth_pb2.LoginResponse(token="", error="Login esuat")

            payload = {
                "iss" : ISSUER,
                "sub" : user.username,
                "user_id" : user.id,
                "role" : user.role,
                "email" : user.email,
                "jti" : str(uuid.uuid4()),
                "exp" : datetime.datetime.utcnow() + datetime.timedelta(minutes=60),
            }

            token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
            return auth_pb2.LoginResponse(token=token, error="")
        finally:
            db.close()

    def ValidateToken(self, request, context):
        db = self.get_db()
        try:
            token = request.token

            is_blacklisted = db.query(models.BlacklistedToken).filter(models.BlacklistedToken.token == token).first()
            if is_blacklisted:
                return auth_pb2.ValidateResponse(valid=False, error="Token invalidat (Logged out)")

            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

            return auth_pb2.ValidateResponse(
                valid=True,
                username=payload.get("sub"),
                role=payload.get("role"),
                user_id=payload.get("user_id"),
                email=payload.get("email"),
                error=""
            )
        except jwt.ExpiredSignatureError:
            return auth_pb2.ValidateResponse(valid=False, error="Token expirat")
        except jwt.InvalidTokenError:
            return auth_pb2.ValidateResponse(valid=False, error="Token invalid")

    def InvalidateToken(self, request, context):
        db = self.get_db()
        try:
            token = request.token

            existing = db.query(models.BlacklistedToken).filter(models.BlacklistedToken.token == token).first()

            if not existing:
                blacklisted_token = models.BlacklistedToken(token=token)
                db.add(blacklisted_token)
                db.commit()
                print(f"Token invalidat si salvat in DB: {token[:15]}...")
            else:
                print(f"Token deja invalidat: {token[:15]}...")
            return auth_pb2.InvalidateResponse(success=True, error="")
        except Exception as e:
            return auth_pb2.InvalidateResponse(success=False, message=str(e))


def init_service_account():
    db = SessionLocal()
    try:
        existing_user = db.query(models.User).filter(models.User.username == SERVICE_USER).first()

        if not existing_user:
            print(f"[IDM Init] Creare automata cont serviciu: {SERVICE_USER}...")
            hashed_pw = pwd_context.hash(SERVICE_PASS)

            service_user = models.User(
                username=SERVICE_USER,
                password_hash=hashed_pw,
                email=SERVICE_EMAIL,
                role=SERVICE_ROLE
            )
            db.add(service_user)
            db.commit()
            print("[IDM Init] Cont serviciu creat cu succes")
        else:
            print(f"[IDM Init] Contul de serviciu {SERVICE_USER} exista deja.")

    except Exception as e:
        print(f"[IDM Init] Eroare la crearea contului de serviciu: {e}")
    finally:
        db.close()

def serve():
    init_service_account()

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    auth_service_instance = AuthService()

    auth_pb2_grpc.add_AuthServiceServicer_to_server(auth_service_instance, server)

    print("Serverul IDM (gRPC) porneste pe portul 50051...")
    server.add_insecure_port('[::]:50051')
    server.start()

    try:
        while True:
            time.sleep(86400)
    except KeyboardInterrupt:
        server.stop(0)

if __name__ == '__main__':
    serve()







