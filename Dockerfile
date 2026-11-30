# 1. Elegir la imagen base de Python (usamos una versión ligera basada en Debian)
FROM python:3.10-slim

# 2. Instalar dependencias del sistema operativo necesarias para compilar librerías pesadas (como dlib y OpenCV)
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    libgtk-3-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

# 3. Establecer el directorio de trabajo dentro del contenedor
WORKDIR /app

# 4. Copiar primero el archivo de dependencias para aprovechar la caché de Docker
COPY requirements.txt .

# 5. Instalar los paquetes de Python especificados en tu requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copiar el resto del código fuente de tu backend al contenedor
COPY backend/ ./backend/

# 7. Indicar en qué puerto va a escuchar la aplicación
EXPOSE 8000

# 8. Comando para encender FastAPI usando uvicorn de manera dinámica (ideal para la nube)
CMD sh -c "uvicorn backend.src.backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"