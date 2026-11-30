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
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, status, Form
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
from backend.database import inicializar_base_datos, obtener_conexion, supabase
from backend.recognizer import identificar_rostros_en_frame
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from dotenv import load_dotenv
import io
import face_recognition
from PIL import Image
import cv2
import numpy as np
import csv
from fastapi.responses import StreamingResponse

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "fallback_key_insegura")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login")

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

# Evento de inicio: Asegurar que la base de datos SQLite esté lista al arrancar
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
    Endpoint para autenticar al administrador consultando Supabase y emitir un token JWT.
    """
    try:
        # Consultar el usuario en Supabase
        response = supabase.table("usuarios").select("*").eq("username", form_data.username).execute()
        usuarios = response.data

        if not usuarios or len(usuarios) == 0:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )

        usuario = usuarios[0]

        # Verificar la contraseña cifrada
        if not verificar_password(form_data.password, usuario["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Crear el token JWT
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = crear_token_acceso(
            data={"sub": usuario["username"], "rol": usuario["rol"]},
            expires_delta=access_token_expires
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer"
        }

    except HTTPException as he:
        raise he
    except Exception as e:
        print("Error en el login con Supabase:", str(e))
        raise HTTPException(status_code=500, detail="Error interno al procesar el inicio de sesión.")


@app.get("/")
def leer_raiz():
    """Endpoint de verificación de estado del servidor."""
    return {"status": "online", "sistema": "SIGE Control Biométrico"}


@app.post("/api/alumnos/registrar")
def registrar_alumno(
    nombre_completo: str = Form(...),
    file: UploadFile = File(...),
    token: str = Depends(oauth2_scheme)
):
    """
    Registra un nuevo alumno guardando su nombre y su embedding facial en Supabase.
    """
    try:
        # 1. Leer la imagen binaria enviada
        contents = file.file.read()
        
        # 2. Usar PIL para abrir la imagen de forma segura
        image_stream = io.BytesIO(contents)
        pil_image = Image.open(image_stream).convert("RGB")
        
        # 3. Convertir a array de numpy compatible con face_recognition
        imagen_cargada = np.array(pil_image)
        
        # 4. Extraer el encoding facial
        encodings = face_recognition.face_encodings(imagen_cargada)
        
        if len(encodings) == 0:
            raise HTTPException(status_code=400, detail="No se detectó ningún rostro en la fotografía.")
        
        encoding_facial = encodings[0].tolist()
        
        # 5. Insertar el registro en la tabla 'alumnos' de Supabase
        supabase.table("alumnos").insert({
            "nombre_completo": nombre_completo,
            "encoding_facial": encoding_facial
        }).execute()
        
        return {"mensaje": f"Alumno '{nombre_completo}' registrado y codificado en la nube exitosamente."}
        
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al registrar al alumno: {str(e)}")


@app.get("/api/asistencias")
def obtener_asistencias():
    """
    Devuelve la bitácora completa de asistencias consultada directamente desde Supabase,
    ordenadas de forma cronológica inversa.
    """
    try:
        # Consultar la tabla asistencias en Supabase ordenadas por ID descendente
        response = supabase.table("asistencias").select("nombre_alumno, fecha_hora").order("id", desc=True).execute()
        
        registros = response.data
        
        # Si Supabase devuelve los datos, los retornamos directamente
        return registros

    except Exception as e:
        print(f"Error al obtener asistencias desde Supabase: {str(e)}")
        raise HTTPException(status_code=500, detail="Error al obtener la bitácora de asistencias.")

@app.post("/api/asistencias/reconocer")
async def registrar_asistencia(file: UploadFile = File(...)):
    """
    Recibe la fotografía capturada desde el navegador, la decodifica, 
    valida la identidad mediante Supabase y registra la asistencia en SQLite.
    """
    try:
        # 1. Leer los bytes del archivo enviado por el frontend
        imagen_bytes = await file.read()

        # 2. Convertir los bytes crudos a un array de numpy para OpenCV
        nparr = np.frombuffer(imagen_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            raise HTTPException(status_code=400, detail="No se pudo decodificar la imagen enviada.")

        # 3. Convertir de BGR (OpenCV) a RGB (face_recognition)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # 4. Identificar el rostro utilizando el motor biométrico
        resultado_reconocimiento = identificar_rostros_en_frame(rgb_frame)

        if not resultado_reconocimiento:
            raise HTTPException(
                status_code=400, 
                detail="Rostro no reconocido o no registrado en el padrón biométrico."
            )

        # Extraer ID y nombre del alumno reconocido
        if isinstance(resultado_reconocimiento, list):
            if len(resultado_reconocimiento) == 0:
                raise HTTPException(status_code=400, detail="Rostro no reconocido.")
            alumno_id = resultado_reconocimiento[0].get("id", "N/A")
            nombre_alumno = resultado_reconocimiento[0].get("nombre", "Desconocido")
        else:
            alumno_id = resultado_reconocimiento.get("id", "N/A")
            nombre_alumno = resultado_reconocimiento.get("nombre", "Desconocido")

        if nombre_alumno == "Desconocido":
            raise HTTPException(status_code=400, detail="El rostro detectado no coincide con ningún alumno registrado.")

        # 5. Registrar la asistencia en SQLite
        # 5. Registrar la asistencia directamente en Supabase
        fecha_hora_actual = datetime.now().isoformat() # Formato compatible con timestamp de Supabase

        response_asistencia = supabase.table("asistencias").insert({
            "alumno_id": int(alumno_id) if str(alumno_id).isdigit() else None,
            "nombre_alumno": nombre_alumno,
            "fecha_hora": fecha_hora_actual
        }).execute()

        return {
            "success": True,
            "mensaje": "Asistencia registrada exitosamente en Supabase",
            "nombre_alumno": nombre_alumno,
            "fecha_hora": fecha_hora_actual
        }

    except HTTPException as he:
        raise he
    except Exception as e:
        print("Ocurrió un error inesperado durante el reconocimiento facial:", str(e))
        raise HTTPException(status_code=500, detail="Error interno al procesar el reconocimiento facial.")


@app.get("/api/asistencias/exportar")
def exportar_asistencias_csv():
    """
    Genera y descarga un archivo CSV con la bitácora completa de asistencias desde Supabase.
    """
    try:
        # 1. Consultar todos los registros en Supabase
        response = supabase.table("asistencias").select("nombre_alumno, fecha_hora").order("id", desc=True).execute()
        registros = response.data

        # 2. Crear un archivo CSV en memoria usando io.StringIO
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Escribir la fila de encabezados
        writer.writerow(["Nombre del Alumno", "Fecha y Hora"])
        
        # Escribir los datos de cada registro
        for reg in registros:
            writer.writerow([reg.get("nombre_alumno"), reg.get("fecha_hora")])
        
        # Volver al inicio del stream de memoria
        output.seek(0)
        
        # 3. Retornar como una respuesta de flujo descargable
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=bitacora_asistencias.csv"}
        )

    except Exception as e:
        print(f"Error al exportar CSV: {str(e)}")
        raise HTTPException(status_code=500, detail="Error interno al generar el archivo CSV.")