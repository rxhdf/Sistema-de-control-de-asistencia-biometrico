"""
Script para inicializar un usuario administrador en SQLite
"""
from passlib.context import CryptContext
from database import obtener_conexion, inicializar_base_datos

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def crear_admin():
    # 1. Asegurar que las tablas existan en la base de datos
    inicializar_base_datos()

    # 2. Conectar e insertar el administrador
    conn = obtener_conexion()
    cursor = conn.cursor()

    username = "admin"
    password_plana = "123456"
    password_hash = pwd_context.hash(password_plana)
    rol = "admin"

    try:
        cursor.execute(
            "INSERT INTO usuarios (username, password_hash, rol) VALUES (?, ?, ?)",
            (username, password_hash, rol)
        )
        conn.commit()
        print(f"¡Usuario administrador '{username}' creado exitosamente!")
    except Exception as e:
        print("El usuario administrador ya existe o ocurrió un error:", e)
    finally:
        conn.close()

if __name__ == "__main__":
    crear_admin()