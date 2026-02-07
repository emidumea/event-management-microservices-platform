from sqlalchemy import Column, Integer, String, Text, ForeignKey, Table, CheckConstraint, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base

pachete_evenimente_association = Table(
    'pachete_evenimente', Base.metadata,
    Column('pachet_id', Integer, ForeignKey('pachete.id', ondelete="CASCADE"), primary_key=True),
    Column('eveniment_id', Integer, ForeignKey('evenimente.id', ondelete="CASCADE"), primary_key=True)
)

class Eveniment(Base):
    __tablename__ = "evenimente"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_owner = Column(Integer, nullable=False)
    nume = Column(String(100), unique=True, nullable=False, index=True)
    locatie = Column(String(150))
    descriere = Column(Text)
    numar_locuri = Column(Integer, CheckConstraint('numar_locuri >= 0'))

    pachete = relationship(
        "Pachet",
        secondary=pachete_evenimente_association,
        back_populates="evenimente"
    )

    bilete = relationship("Bilet", back_populates="eveniment")


class Pachet(Base):
    __tablename__ = "pachete"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_owner = Column(Integer, nullable=False)
    nume = Column(String(100), unique=True, nullable=False, index=True)
    locatie = Column(String(150))
    descriere = Column(Text)

    numar_locuri = Column(Integer, CheckConstraint('numar_locuri >= 0'))

    evenimente = relationship(
        "Eveniment",
        secondary=pachete_evenimente_association,
        back_populates="pachete"
    )

    bilete = relationship("Bilet", back_populates="pachet")

class Bilet(Base):
    __tablename__ = "bilete"

    cod = Column(String(50), primary_key=True, index=True)
    id_client = Column(Integer, nullable=False)
    data_achizitie = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    eveniment_id = Column(Integer, ForeignKey("evenimente.id"), nullable=True)
    pachet_id = Column(Integer, ForeignKey("pachete.id"), nullable=True)

    eveniment = relationship("Eveniment", back_populates="bilete")
    pachet = relationship("Pachet", back_populates="bilete")
