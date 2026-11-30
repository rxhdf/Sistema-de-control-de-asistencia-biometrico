"""
==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: database.py
   Propósito: Configuración de la base de datos SQLite para asistencias y cliente Supabase
   Fecha: Noviembre 2026
==========================================================================
"""

import sqlite3
from pathlib import Path
import os
from supabase import create_client, Client
from dotenv import load_dotenv

# Definir la ruta de la base de datos SQLite local (para las asistencias)
DB_PATH = Path(__file__).resolve().parent.parent.parent / "asistencia.db"

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Cliente oficial de Supabase para la nube
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def obtener_conexion():
    """Establece y devuelve una conexión con la base de datos SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acceder a las columnas por nombre
    return conn

def inicializar_base_datos():
    """Crea la tabla 'asistencias' en SQLite si no existe."""
    conn = obtener_conexion()
    cursor = conn.cursor()

    # Tabla de registros de asistencia local
    # Guardamos el ID del alumno (traído de Supabase) y su nombre para mayor facilidad
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asistencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alumno_id TEXT NOT NULL,
            nombre_alumno TEXT NOT NULL,
            fecha_hora TEXT NOT NULL
        )
    """)

    # Tabla de usuarios del sistema (login administrativo)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()
    print(f"Base de datos SQLite configurada correctamente en: {DB_PATH}")

if __name__ == "__main__":
    inicializar_base_datos()