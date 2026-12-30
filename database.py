import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv() #Abro el archivo env que tiene mi DATABASE_URL 

DATABASE_URL= os.getenv("DATABASE_URL") #Leo lo que hay dentro de DATABASE_URL
engine= create_engine(DATABASE_URL) #Le digo a SQLALCHEMY que se conecte a superbase . Une mi FASTAPI con mi superbase

SessionLocal= sessionmaker(autoflush=False, autocommit=False, bind=engine) #Es la ventanilla que va a resolver las peticiones de los jefes
Base= declarative_base() #Es el que le dice a SQLALCHEMY que las clases de python en model van a hacer tablas SQL

def get_base():
    db= SessionLocal() # Cuando llega una peticion del jefe se le abre la ventanilla para antenderlo
    try:
        yield db # Se le presta una ruta (ejemplo: guardar_registro)
    finally:
        db.close() # Cuando termina la peticion la cierra