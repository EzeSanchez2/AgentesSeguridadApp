from datetime import datetime
from typing import Optional
from pydantic import BaseModel


# --- AGENTES ---

class AgenteBase(BaseModel):
    legajo:str
    nombre_completo:str

#Lo que se manda desde Flet al crear un agente
class AgenteCreate(AgenteBase):
    pass

#Lo que devuelve FastApi a la hora de consultar un agente
class AgenteResponse(AgenteBase):
    id:int

    class Config:
        from_attributes = True

# --- REGISTROS --- 

# Lo que manda el jefe desde el formulario
class RegistroCreate(BaseModel):
    legajo: str 
    tipo: str
    motivo: str
    jefe_autoriza: str
    fecha_hora: datetime

# Lo que devuelve FastApi en el historial
class RegistroResponse(BaseModel):
    id:int
    tipo: str
    motivo: str
    jefe_autoriza: str
    fecha_hora:datetime
    agente:AgenteResponse

    class Config:
        from_attributes = True

class ActualizarHorario(BaseModel):
    cumplio_horario: bool