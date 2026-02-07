from sqlalchemy import Column, Integer, String, Enum as SqlEnum, DateTime
import enum
from .database import Base
import datetime

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    OWNER = "owner"
    CLIENT = "client"
    SERVICE = "service"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    role = Column(SqlEnum(UserRole), default=UserRole.CLIENT, nullable=False)

class BlacklistedToken(Base):
    __tablename__ = "blacklisted_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(500), unique=True, index=True, nullable=False)
    blacklisted_at = Column(DateTime, default=datetime.datetime.utcnow)