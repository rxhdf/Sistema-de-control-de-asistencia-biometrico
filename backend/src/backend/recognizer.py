import numpy as np
import face_recognition
from .database import supabase

def cargar_rostros_autorizados():
    """
    Consulta los embeddings faciales almacenados en la nube de Supabase.
    Retorna dos listas sincronizadas: nombres y encodings (arrays de numpy).
    """
    try:
        # 1. Realiza una consulta a la tabla 'alumnos' en Supabase para obtener nombre y vector facial
        response = supabase.table("alumnos").select("nombre_completo, encoding_facial").execute()
        data = response.data
        
        nombres = []
        encodings = []
        
        # 2. Si no hay registros en la base de datos, retorna listas vacías
        if not data:
            return nombres, encodings

        # 3. Recorre cada registro obtenido de la base de datos
        for alumno in data:
            nombres.append(alumno["nombre_completo"])
            
            # Supabase almacena el vector como una lista JSON; 
            # aquí lo convertimos de vuelta a un arreglo de NumPy de 128 dimensiones (float).
            encoding_vector = np.array(alumno["encoding_facial"], dtype=float)
            encodings.append(encoding_vector)
            
        return nombres, encodings
        
    except Exception as e:
        # Captura cualquier error de conexión o consulta y lo muestra en consola
        print(f"Error al cargar rostros desde Supabase: {str(e)}")
        return [], []


def identificar_rostros_en_frame(rgb_frame):
    """
    Analiza una imagen o frame de video para identificar si hay un rostro conocido.
    """
    # 1. Consulta todos los alumnos (incluyendo ID) desde Supabase
    response = supabase.table("alumnos").select("id, nombre_completo, encoding_facial").execute()
    alumnos = response.data

    # Si la base de datos está vacía, no hay nada que comparar
    if not alumnos:
        return None

    conocidos_encodings = []
    conocidos_info = []

    # 2. Prepara las listas con los vectores y la información de cada alumno registrado
    for alumno in alumnos:
        # Convierte el vector almacenado en JSONB a un array de NumPy
        vector = np.array(alumno["encoding_facial"], dtype=float)
        conocidos_encodings.append(vector)
        
        # Guarda la información básica para identificar al alumno cuando haya coincidencia
        conocidos_info.append({
            "id": alumno["id"],
            "nombre": alumno["nombre_completo"]
        })

    # 3. Detecta las coordenadas y calcula los vectores faciales de los rostros presentes en el frame actual
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    # 4. Compara cada rostro detectado en el video con la lista de rostros conocidos de Supabase
    for face_encoding in face_encodings:
        # 'tolerance=0.6' define la rigurosidad de la coincidencia (menor número = más estricto)
        matches = face_recognition.compare_faces(conocidos_encodings, face_encoding, tolerance=0.6)
        
        # Si encuentra al menos una coincidencia (True)
        if True in matches:
            # Obtiene el índice del primer rostro que hizo match
            first_match_index = matches.index(True)
            # Retorna el diccionario con la información del alumno identificado
            return conocidos_info[first_match_index]

    # Si ningún rostro coincide con los registros, retorna None
    return None