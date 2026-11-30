"""
==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: recognizer.py
   Propósito: Motor de procesamiento biométrico y reconocimiento facial
   Fecha: Noviembre 2026
==========================================================================
"""

from pathlib import Path
import face_recognition
import cv2
import numpy as np
from backend.database import obtener_conexion

# Definir rutas relativas basadas en la estructura del proyecto con uv
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
FOTOS_DIR = BASE_DIR / "fotos_alumnos"

def cargar_padron_biometrico():
    """
    Carga las imágenes de la carpeta fotos_alumnos, extrae sus codificaciones 
    y las vincula con la base de datos SQLite.
    """
    conn = obtener_conexion()
    cursor = conn.cursor()

    # Asegurarnos de que la carpeta de fotos exista
    FOTOS_DIR.mkdir(parents=True, exist_ok=True)

    conocidos_encodings = []
    conocidos_nombres = []
    conocidos_ids = []

    # Recorrer los archivos de imagen en la carpeta
    for archivo_foto in FOTOS_DIR.glob("*.*"):
        if archivo_foto.suffix.lower() in [".jpg", ".jpeg", ".png"]:
            nombre_alumno = archivo_foto.stem.replace("_", " ") # Ejemplo: "Juan_Perez" -> "Juan Perez"
            ruta_relativa = str(archivo_foto.relative_to(BASE_DIR))

            # Verificar si el alumno ya existe en la base de datos
            cursor.execute("SELECT id FROM alumnos WHERE foto_referencia = ?", (ruta_relativa,))
            resultado = cursor.fetchone()

            if not resultado:
                # Si no existe, registrarlo automáticamente en SQLite
                cursor.execute(
                    "INSERT INTO alumnos (nombre_completo, foto_referencia) VALUES (?, ?)",
                    (nombre_alumno, ruta_relativa)
                )
                conn.commit()
                alumno_id = cursor.lastrowid
            else:
                alumno_id = resultado["id"]

            # Cargar imagen y extraer codificación biométrica
            imagen_cargada = face_recognition.load_image_file(str(archivo_foto))
            encodings = face_recognition.face_encodings(imagen_cargada)

            if len(encodings) > 0:
                conocidos_encodings.append(encodings[0])
                conocidos_nombres.append(nombre_alumno)
                conocidos_ids.append(alumno_id)
            else:
                print(f"Advertencia: No se pudo detectar un rostro claro en {archivo_foto.name}")

    conn.close()
    return conocidos_encodings, conocidos_nombres, conocidos_ids

def identificar_rostro(imagen_bytes):
    """
    Recibe la imagen en bytes enviada desde el navegador, la procesa 
    y busca coincidencias en el padrón biométrico.
    Retorna el ID y nombre del alumno si hay coincidencia, o None.
    """
    # Convertir los bytes recibidos a un arreglo numpy para OpenCV
    nparr = np.frombuffer(imagen_bytes, np.uint8)
    imagen_captura = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if imagen_captura is None:
        return None

    # Convertir de BGR (OpenCV) a RGB (face_recognition)
    rgb_captura = cv2.cvtColor(imagen_captura, cv2.COLOR_BGR2RGB)

    # Detectar rostros y codificaciones en la captura actual
    rostros_captura = face_recognition.face_locations(rgb_captura)
    encodings_captura = face_recognition.face_encodings(rgb_captura, rostros_captura)

    if len(encodings_captura) == 0:
        return None  # No se detectó ningún rostro en la foto

    # Cargar padrón actual
    conocidos_encodings, conocidos_nombres, conocidos_ids = cargar_padron_biometrico()

    if len(conocidos_encodings) == 0:
        return None  # No hay alumnos registrados en el sistema

    # Comparar el rostro capturado con los rostros conocidos del padrón
    for encoding_captura in encodings_captura:
        # Calcular distancias (menor distancia = mayor similitud)
        distancias = face_recognition.face_distance(conocidos_encodings, encoding_captura)
        mejor_match_index = np.argmin(distancias)

        # Umbral de confianza estricto (0.45 a 0.50 es el estándar recomendado)
        if distancias[mejor_match_index] < 0.48:
            return {
                "id": conocidos_ids[mejor_match_index],
                "nombre": conocidos_nombres[mejor_match_index]
            }

    return None  # Rostro no reconocido