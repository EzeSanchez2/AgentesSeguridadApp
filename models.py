from datetime import datetime
from sqlalchemy import Column , Integer , String , Boolean , DateTime , ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Agente(Base): 
    __tablename__ = "agentes"

    id= Column(Integer, primary_key=True , index=True)
    legajo=Column(String , unique=True , index=True, nullable=False)
    nombre_completo=Column(String , nullable=False)

    #cascade="all, delete-orphan" borra todos sus registros al borrar al agente
    registros = relationship(
        "Registro" , 
        back_populates="agente",
        cascade="all, delete-orphan"
    )

class Registro(Base):
    __tablename__= "registros"

    id= Column(Integer, primary_key=True, index=True)
    agente_id=Column(
        Integer, 
        ForeignKey("agentes.id" , ondelete="CASCADE"),
        nullable= False
    )
    tipo=Column(String,nullable=False)
    motivo=Column(String,nullable=False)
    jefe_autoriza=Column(String, nullable=False)
    fecha_hora=Column(DateTime, default=datetime.utcnow)
    cumplio_horario=Column(Boolean,default=False, nullable=False)

    agente= relationship(
        "Agente",
        back_populates="registros"
    )
