from passlib.context import CryptContext
from database import supabase
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def crear_admin_supabase():
    username = "admin"
    password_plana = "123456"
    password_hash = pwd_context.hash(password_plana)
    
    # Insertar directamente en Supabase
    response = supabase.table("usuarios").insert({
        "username": username,
        "password_hash": password_hash,
        "rol": "administrador"
    }).execute()
    
    print("¡Administrador creado en Supabase exitosamente!", response)

if __name__ == "__main__":
    crear_admin_supabase()