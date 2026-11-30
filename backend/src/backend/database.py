"""
==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: database.py
   Propósito: Configuración de la base de datos SQLite y gestión de tablas
   Fecha: Noviembre 2026
==========================================================================
"""

import sqlite3
from pathlib import Path

# Definir la ruta de la base de datos (se ubicará en la raíz del proyecto backend)
DB_PATH = Path(__file__).resolve().parent.parent.parent / "asistencia.db"

def obtener_conexion():
    """Establece y devuelve una conexión con la base de datos SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permite acceder a las columnas por nombre (diccionarios)
    return conn

def inicializar_base_datos():
    """Crea las tablas 'alumnos' y 'asistencias' si no existen en la base de datos."""
    conn = obtener_conexion()
    cursor = conn.cursor()

    # 1. Tabla de alumnos (Padrón biométrico con nombre y ruta de referencia)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alumnos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_completo TEXT NOT NULL,
            foto_referencia TEXT NOT NULL
        )
    """)

    # 2. Tabla de registros de asistencia (Relacionada con alumnos)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS asistencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alumno_id INTEGER NOT NULL,
            fecha_hora TEXT NOT NULL,
            FOREIGN KEY (alumno_id) REFERENCES alumnos (id)
        )
    """)
    # 3. Tabla de usuarios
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