"""
==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: main.py
   Propósito: Servidor FastAPI y gestión de endpoints web
   Fecha: Noviembre 2026
==========================================================================
"""

import os
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
from backend.database import inicializar_base_datos, obtener_conexion
from backend.recognizer import identificar_rostro
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from dotenv import load_dotenv


load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "fallback_key_insegura")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACESS_TOKEN_EXPIRE_MINUTES", 60))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_schema = OAuth2PasswordBearer(tokenUrl="api/login")

# Inicializar la aplicación FastAPI
app = FastAPI(
    title="API de Control Biométrico",
    version="1.0.0",
    description="Backend para el registro automático de asistencias mediante reconocimiento facial."
)

# Configurar CORS para permitir peticiones desde cualquier origen (Frontend HTML/JS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción se recomienda restringir a dominios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Evento de inicio: Asegurar que la base de datos esté lista al arrancar el servidor
@app.on_event("startup")
def startup_event():
    inicializar_base_datos()

def verificar_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def crear_token_acceso(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/api/login")
def login_administrador(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Endpoint para autenticar al administrador y emitir un token JWT.
    Espera los campos 'username' y 'password' en formato form-urlencoded.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    
    # Consultar el usuario en la base de datos
    cursor.execute("SELECT * FROM usuarios WHERE username = ?", (form_data.username,))
    usuario = cursor.fetchone()
    conn.close()

    # Validar si el usuario existe y si la contraseña coincide con el hash
    if not usuario or not verificar_password(form_data.password, usuario["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Generar el token de acceso con los datos del usuario (sub y rol)
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = crear_token_acceso(
        data={"sub": usuario["username"], "rol": usuario["rol"]},
        expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


@app.get("/")
def leer_raiz():
    """Endpoint de verificación de estado del servidor."""
    return {"status": "online", "sistema": "SIGE Control Biométrico"}

@app.get("/api/asistencias")
def obtener_asistencias():
    """
    Devuelve la bitácora completa de asistencias ordenadas de forma cronológica inversa.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()
    
    query = """
        SELECT a.nombre_completo, ast.fecha_hora 
        FROM asistencias ast
        JOIN alumnos a ON ast.alumno_id = a.id
        ORDER BY ast.id DESC
    """
    cursor.execute(query)
    registros = cursor.fetchall()
    conn.close()

    # Convertir las filas de SQLite a una lista de diccionarios JSON
    lista_asistencias = [
        {"nombre_alumno": fila["nombre_completo"], "fecha_hora": fila["fecha_hora"]}
        for fila in registros
    ]
    
    return lista_asistencias

@app.post("/api/registrar")
async def registrar_asistencia(file: UploadFile = File(...)):
    """
    Recibe la fotografía capturada desde el navegador, la procesa biométricamente,
    valida la identidad y registra la asistencia en SQLite si el alumno es reconocido.
    """
    try:
        # Leer los bytes del archivo enviado por el frontend
        imagen_bytes = await file.read()

        # Identificar el rostro utilizando el motor biométrico
        resultado_reconocimiento = identificar_rostro(imagen_bytes)

        if not resultado_reconocimiento:
            raise HTTPException(
                status_code=400, 
                detail="Rostro no reconocido o no registrado en el padrón biométrico."
            )

        alumno_id = resultado_reconocimiento["id"]
        nombre_alumno = resultado_reconocimiento["nombre"]

        # Obtener la fecha y hora actual en formato legible
        fecha_hora_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Guardar el registro en la base de datos SQLite
        conn = obtener_conexion()
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO asistencias (alumno_id, fecha_hora) VALUES (?, ?)",
            (alumno_id, fecha_hora_actual)
        )
        conn.commit()
        conn.close()

        return {
            "success": True,
            "mensaje": "Asistencia registrada exitosamente",
            "nombre_alumno": nombre_alumno,
            "fecha_hora": fecha_hora_actual
        }

    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Error interno en el servidor: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno al procesar el reconocimiento facial.")