import numpy as np
import face_recognition
from backend.database import supabase

def cargar_rostros_autorizados():
    """
    Consulta los embeddings faciales almacenados en la nube de Supabase.
    Retorna dos listas sincronizadas: nombres y encodings (arrays de numpy).
    """
    try:
        response = supabase.table("alumnos").select("nombre_completo, encoding_facial").execute()
        data = response.data
        
        nombres = []
        encodings = []
        
        if not data:
            return nombres, encodings

        for alumno in data:
            nombres.append(alumno["nombre_completo"])
            # Supabase devuelve el JSONB como una lista de Python; 
            # lo convertimos de vuelta a un array de numpy de 128 dimensiones.
            encoding_vector = np.array(alumno["encoding_facial"], dtype=float)
            encodings.append(encoding_vector)
            
        return nombres, encodings
        
    except Exception as e:
        print(f"Error al cargar rostros desde Supabase: {str(e)}")
        return [], []


def identificar_rostros_en_frame(rgb_frame):
    # 1. Consultar todos los alumnos y sus encodings desde Supabase
    response = supabase.table("alumnos").select("id, nombre_completo, encoding_facial").execute()
    alumnos = response.data

    if not alumnos:
        return None

    conocidos_encodings = []
    conocidos_info = []

    for alumno in alumnos:
        # El encoding viene como lista guardada en JSONB, lo convertimos a numpy array
        vector = np.array(alumno["encoding_facial"], dtype=float)
        conocidos_encodings.append(vector)
        conocidos_info.append({
            "id": alumno["id"],
            "nombre": alumno["nombre_completo"]
        })

    # 2. Detectar rostros en el frame actual
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    for face_encoding in face_encodings:
        # Comparar con los rostros de Supabase
        matches = face_recognition.compare_faces(conocidos_encodings, face_encoding, tolerance=0.6)
        
        if True in matches:
            first_match_index = matches.index(True)
            return conocidos_info[first_match_index]

    return None