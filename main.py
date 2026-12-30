import models
import schemas
from schemas import ActualizarHorario
from database import get_base
from typing import List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, case, extract, and_ , literal

#Creamos el servidor
app=FastAPI(title="Sistema de autorizacion de agentes")


#Es un permiso de seguridad. 
#Las apps bloquean peticiones que vienen de otro origen
app.add_middleware(  
    CORSMiddleware,
    allow_origins=["*"], #le decís "dejá pasar peticiones desde cualquier lado"
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# ---AGENTES ---

                     #Le dice a FastApi que formato tiene que devolver.
@app.post("/agentes", response_model= schemas.AgenteResponse, status_code= status.HTTP_201_CREATED) 
def crear_agente(agente:schemas.AgenteCreate, db: Session=Depends(get_base)):#FastAPI lee el JSON que mandó Flet y lo valida automáticamente contra tu molde AgenteCreate
    existente= db.query(models.Agente).filter(models.Agente.legajo == agente.legajo).first()
    if existente:
        raise HTTPException(
            status_code=400,
            detail=f"Ya existe un agente con el legajo {agente.legajo}"
        )
    nuevo_agente= models.Agente(**agente.model_dump())
    db.add(nuevo_agente)
    db.commit()
    db.refresh(nuevo_agente)
    return nuevo_agente


@app.get("/agentes", response_model=List[schemas.AgenteResponse])
def listar_agentes(db: Session = Depends(get_base)):
    return db.query(models.Agente).order_by(models.Agente.nombre_completo).all()



@app.get("/agentes/{legajo}", response_model=schemas.AgenteResponse)
def obtener_agente_por_legajo(legajo: str, db: Session = Depends(get_base)):
    agente = db.query(models.Agente).filter(models.Agente.legajo == legajo).first()
    if not agente:
        raise HTTPException(status_code=404, detail="Legajo no encontrado")
    return agente

@app.delete("/agentes/{legajo}", status_code=status.HTTP_200_OK)
def eliminar_agente(legajo: str, db: Session = Depends(get_base)):
    agente= db.query(models.Agente).filter(models.Agente.legajo == legajo).first()
    if not agente:
        raise HTTPException(status_code=404, detail="Legajo no encontrado")
    db.delete(agente)
    db.commit()
    return {"mensaje": f"Agente con legajo {legajo} eliminado"}


# --- REGISTROS ---
@app.post("/registros", response_model=schemas.RegistroResponse,status_code=status.HTTP_201_CREATED)
def crear_registro(registro:schemas.RegistroCreate, db: Session = Depends(get_base)):
    agente= db.query(models.Agente).filter(models.Agente.legajo == registro.legajo).first()
    if not agente:
        raise HTTPException(
            status_code=404,
            detail=f"No existe un agente con el legajo {registro.legajo}"
        )

    duplicado=(
        db.query(models.Registro)
        .filter(
            models.Registro.agente_id == agente.id,
            models.Registro.tipo == registro.tipo,
            models.Registro.fecha_hora == registro.fecha_hora,
        )
        .first()
    )
    if duplicado:
        raise HTTPException(
            status_code=400,
            detail="Ya existe un pedido registrado para este agente con el mismo tipo, fecha y hora."
        )
    
    nuevo_registro= models.Registro(
        agente_id=agente.id,
        tipo= registro.tipo,
        motivo= registro.motivo,
        jefe_autoriza= registro.jefe_autoriza,
        fecha_hora= registro.fecha_hora
    )

    db.add(nuevo_registro)
    db.commit()
    db.refresh(nuevo_registro)
    return nuevo_registro

@app.get("/registros", response_model=List[schemas.RegistroResponse])
def listar_registros(db: Session=Depends(get_base)):
    return(
        db.query(models.Registro)
        .order_by(models.Registro.fecha_hora.desc())
        .all()
    )

@app.delete("/registros/{registro_id}", status_code=status.HTTP_200_OK)
def eliminar_registro(registro_id:int, db: Session = Depends(get_base)):
    registro=db.query(models.Registro).filter(models.Registro.id == registro_id).first()
    if not registro:
        raise HTTPException(
            status_code=404,
            detail="Registro no encontrado"
        )

    db.delete(registro)
    db.commit()
    return {"mensaje": f"Registro {registro_id} eliminado"}

@app.get("/historial/resumen")
def resumen_historial(anio:int, mes:int | None = None,db: Session=Depends(get_base)):
    no_cumplio= models.Registro.cumplio_horario == False 

    q= (
        db.query(
            models.Agente.legajo,
            models.Agente.nombre_completo,
            func.sum(
                case((and_(no_cumplio, models.Registro.tipo == "retiro", extract("month", models.Registro.fecha_hora) == mes), 1), else_=0)
            ).label("retiros_mes") if mes else literal(0).label("retiros_mes"),
             func.sum(
                case((and_(no_cumplio, models.Registro.tipo == "ingreso", extract("month", models.Registro.fecha_hora) == mes), 1), else_=0)
            ).label("ingresos_mes") if mes else literal(0).label("ingresos_mes"),
            func.sum(
                case((and_(no_cumplio, models.Registro.tipo == "retiro"), 1), else_=0)
            ).label("retiros_anio"), 
             func.sum(
                case((and_(no_cumplio, models.Registro.tipo == "ingreso"), 1), else_=0)
            ).label("ingresos_anio") ,
        )
        .join(models.Registro, models.Registro.agente_id == models.Agente.id)
        .filter(extract("year",models.Registro.fecha_hora) == anio)
        .group_by(models.Agente.id)
        .order_by(func.max(models.Registro.fecha_hora).desc())
    )
    return [dict(row._mapping) for row in q.all()]

@app.get("/agentes/{legajo}/registros")
def obtener_registro_agente(legajo: str,anio: int,mes: int | None = None,db: Session = Depends(get_base)):
    agente = db.query(models.Agente).filter(models.Agente.legajo == legajo).first()
    if not agente:
        raise HTTPException(status_code=404, detail="Agente no encontrado")

    q = (
        db.query(models.Registro)
        .filter(
            models.Registro.agente_id == agente.id,
            func.extract("year", models.Registro.fecha_hora) == anio,
        )
    )
    if mes is not None:
        q = q.filter(func.extract("month", models.Registro.fecha_hora) == mes)

    registros = q.order_by(models.Registro.fecha_hora.desc()).all()

    return [
        {
            "id": r.id,
            "tipo": r.tipo,
            "fecha_hora": r.fecha_hora.isoformat(),
            "jefe_autoriza": r.jefe_autoriza,
            "motivo": r.motivo,
            "cumplio_horario": r.cumplio_horario,
        }
        for r in registros
    ]


@app.patch("/registros/{registro_id}")
def actualizar_cumplio_horario(
    registro_id: int,
    datos:ActualizarHorario ,
    db: Session = Depends(get_base),
):
    registro = db.query(models.Registro).filter(models.Registro.id == registro_id).first()
    if not registro:
        raise HTTPException(status_code=404, detail="Registro no encontrado")

    registro.cumplio_horario = datos.cumplio_horario
    db.commit()
    db.refresh(registro)
    return {"id": registro.id, "cumplio_horario": registro.cumplio_horario}

