# Documentación técnica — Control Biométrico (SIGE)

Nov 29, 2026 · @Santiago

## 1. Resumen del sistema

Control Biométrico (también llamado SIGE Biométrico) registra la asistencia de alumnos comparando una foto tomada con la cámara web contra fotos de referencia, y guarda cada coincidencia en una base SQLite. El sistema tiene dos partes independientes: una API en FastAPI (Python 3.11+) y un frontend estático en HTML, CSS y JavaScript sin framework.

| Capa | Tecnología | Función |
| --- | --- | --- |
| API | FastAPI + Uvicorn | Endpoints REST, CORS, emisión de JWT |
| Biometría | face\_recognition (dlib) + OpenCV + NumPy | Codificación y comparación de rostros |
| Persistencia | SQLite (`sqlite3` de la biblioteca estándar) | Alumnos, asistencias y usuarios |
| Autenticación | python-jose (JWT HS256) + passlib/bcrypt | Login del administrador |
| Frontend | HTML5, Bootstrap 5.3 (CDN), CSS propio, JS vanilla | Terminal de captura y bitácora |
| Gestión de paquetes | uv (backend `uv_build`) | Entorno y dependencias, con `uv.lock` |

### Estructura de carpetas

```text
.
├── backend/
│   ├── pyproject.toml          # metadatos y dependencias (requires-python >=3.11)
│   ├── uv.lock                 # versiones fijadas
│   ├── .python-version         # 3.11
│   ├── README.md               # vacío
│   └── src/backend/
│       ├── __init__.py         # función main() de plantilla (no usada)
│       ├── main.py             # app FastAPI, endpoints, JWT
│       ├── database.py         # conexión SQLite y creación de tablas
│       ├── recognizer.py       # motor de reconocimiento facial
│       └── crear_admin.py      # script que crea el usuario admin
├── frontend/
│   ├── index.html              # terminal de captura + bitácora
│   ├── login.html              # pantalla de acceso
│   ├── css/styles.css          # sistema de diseño "Institutional Excellence"
│   └── js/app.js               # lógica del panel principal
└── fotos_alumnos/
    └── Ariel.jpg               # foto de referencia (el nombre del archivo es el nombre del alumno)
```

El archivo `asistencia.db` no viene en el zip: se crea en `backend/` la primera vez que arranca la API.

## 2. Arquitectura

Es una arquitectura cliente-servidor de dos capas: el navegador captura la foto y la API la identifica y guarda la asistencia en SQLite. El servidor no guarda sesiones; la identidad del administrador viaja en un JWT.

&#91;embedded content: arquitectura · 3 capas, 8 componentes\]

Las flechas indican quién llama a quién: `main.py` usa `recognizer.py` y `database.py`, y `recognizer.py` también usa `database.py` para dar de alta a los alumnos nuevos.

Decisiones de diseño que definen el sistema:

- **El padrón biométrico es una carpeta.** Cada imagen `.jpg`, `.jpeg` o `.png` de `fotos_alumnos/` es un alumno; el nombre del archivo (con `_` convertido en espacio) es su nombre. No hay alta de alumnos por API.
- **SQLite como única persistencia.** El archivo `asistencia.db` vive en `backend/`; cada operación abre y cierra su propia conexión.
- **Frontend sin build.** Son archivos estáticos que se sirven con cualquier servidor HTTP; la URL de la API está escrita en el código (`http://localhost:8000`).
- **CORS abierto** (`allow_origins=["*"]`) para que el frontend pueda llamar a la API desde otro puerto u origen.

### Flujo A — registro de asistencia (`POST /api/registrar`)

1. El navegador abre la cámara con `getUserMedia` (640×480 ideal) y el usuario pulsa **Registrar Asistencia**.
2. `app.js` dibuja el fotograma en un `<canvas>` oculto, lo voltea horizontalmente (revierte el efecto espejo del CSS), lo exporta como JPEG con calidad 0.85 y lo envía como `multipart/form-data` en el campo `file`.
3. `main.py` lee los bytes y llama a `identificar_rostro()`.
4. `recognizer.py` decodifica la imagen con OpenCV, la pasa de BGR a RGB, detecta rostros y calcula su codificación facial.
5. En esa misma llamada vuelve a cargar el padrón: recorre `fotos_alumnos/`, da de alta en SQLite a los alumnos nuevos y calcula la codificación de cada foto.
6. Compara con `face_distance` y toma la menor distancia; si es menor que 0.48 hay coincidencia.
7. `main.py` inserta `(alumno_id, fecha_hora)` en `asistencias` y responde con el nombre y la fecha. Sin coincidencia responde HTTP 400.

### Flujo B — autenticación del administrador

1. Al cargar `index.html`, `app.js` busca `sige_token` en `localStorage`; si no existe, redirige a `login.html`.
2. `login.html` envía `username` y `password` (form-urlencoded) a `POST /api/login`.
3. La API busca al usuario en la tabla `usuarios`, verifica la contraseña con bcrypt y emite un JWT HS256 con los claims `sub`, `rol` y `exp`.
4. El frontend guarda el token en `localStorage`, redirige a `index.html` y lo envía como `Authorization: Bearer` al pedir `GET /api/asistencias`.

Hoy el backend emite el token pero no lo valida en ningún endpoint, así que solo controla el acceso en la interfaz. El detalle y la corrección están en la sección 7.

## 3. Modelo de datos y API REST

La base tiene tres tablas, creadas por `inicializar_base_datos()`, y la API expone cuatro endpoints. FastAPI genera además la documentación interactiva en `/docs` (Swagger) y `/redoc`.

### Tablas SQLite

| Tabla | Columna | Tipo | Notas |
| --- | --- | --- | --- |
| `alumnos` | `id` | INTEGER PK AUTOINCREMENT |  |
| `alumnos` | `nombre_completo` | TEXT NOT NULL | Sale del nombre del archivo de foto |
| `alumnos` | `foto_referencia` | TEXT NOT NULL | Ruta relativa a la raíz del proyecto, p. ej. `fotos_alumnos/Ariel.jpg` |
| `asistencias` | `id` | INTEGER PK AUTOINCREMENT |  |
| `asistencias` | `alumno_id` | INTEGER NOT NULL | FK → `alumnos.id` |
| `asistencias` | `fecha_hora` | TEXT NOT NULL | `YYYY-MM-DD HH:MM:SS`, hora local del servidor |
| `usuarios` | `id` | INTEGER PK AUTOINCREMENT |  |
| `usuarios` | `username` | TEXT UNIQUE NOT NULL |  |
| `usuarios` | `password_hash` | TEXT NOT NULL | Hash bcrypt (passlib) |
| `usuarios` | `rol` | TEXT NOT NULL | Se guarda en el JWT; hoy solo existe `admin` |

### Endpoints

| Método y ruta | Entrada | Respuesta correcta | Errores |
| --- | --- | --- | --- |
| `GET /` | — | `{"status": "online", "sistema": "SIGE Control Biométrico"}` | — |
| `POST /api/login` | Form-urlencoded: `username`, `password` | `{"access_token": "<jwt>", "token_type": "bearer"}` | 401 "Usuario o contraseña incorrectos" |
| `GET /api/asistencias` | Header `Authorization: Bearer <jwt>` (lo envía el frontend; el backend no lo exige) | Lista `[{"nombre_alumno", "fecha_hora"}]`, la más reciente primero | — |
| `POST /api/registrar` | Multipart: campo `file` con la imagen | `{"success": true, "mensaje", "nombre_alumno", "fecha_hora"}` | 400 rostro no reconocido o sin padrón; 500 error interno |

Ejemplo de prueba con `curl`:

```bash
# Obtener token
curl -X POST http://localhost:8000/api/login -d "username=admin&password=123456"

# Registrar asistencia con una foto
curl -X POST http://localhost:8000/api/registrar -F "file=@captura.jpg"

# Consultar la bitácora
curl http://localhost:8000/api/asistencias -H "Authorization: Bearer <token>"
```

## 4. Backend: módulos y archivos

El backend es un paquete Python (`backend`, layout `src/`) con cuatro módulos de código. `main.py` depende de `database.py` y `recognizer.py`; `recognizer.py` depende de `database.py`.

### `main.py` — servidor FastAPI (175 líneas)

Punto de entrada de la aplicación (`backend.main:app`).

- **Configuración:** `load_dotenv()` lee un `.env` y define `SECRET_KEY`, `ALGORITHM` y la duración del token (sección 6).
- **Seguridad:** `CryptContext(schemes=["bcrypt"])` para contraseñas; `verificar_password()` compara texto plano contra hash; `crear_token_acceso(data, expires_delta)` firma el JWT y añade `exp` (15 minutos si no se indica duración).
- **Aplicación:** `FastAPI(title="API de Control Biométrico", version="1.0.0")`, middleware CORS y un evento `startup` que llama a `inicializar_base_datos()`.
- **Endpoints:** `leer_raiz` (`GET /`), `login_administrador` (`POST /api/login`), `obtener_asistencias` (`GET /api/asistencias`, un `JOIN` entre `asistencias` y `alumnos` ordenado por `id` descendente) y `registrar_asistencia` (`POST /api/registrar`, asíncrono por la lectura del archivo).
- **Manejo de errores:** `registrar_asistencia` deja pasar las `HTTPException` y convierte cualquier otra excepción en un 500 genérico, imprimiendo el detalle en consola.
- **Pendiente de usar:** `oauth2_schema = OAuth2PasswordBearer(...)` está declarado pero ningún endpoint lo utiliza como dependencia.

### `recognizer.py` — motor biométrico (112 líneas)

| Elemento | Qué hace |
| --- | --- |
| `BASE_DIR`, `FOTOS_DIR` | Raíz del proyecto (cuatro niveles arriba del archivo) y la carpeta `fotos_alumnos/`, que se crea si no existe |
| `cargar_padron_biometrico()` | Recorre las fotos, inserta en `alumnos` las que aún no están (busca por `foto_referencia`), calcula la primera codificación facial de cada foto y devuelve tres listas paralelas: codificaciones, nombres e ids. Si una foto no tiene rostro detectable, imprime una advertencia y la omite del padrón |
| `identificar_rostro(imagen_bytes)` | Decodifica los bytes con OpenCV, detecta rostros, carga el padrón y compara cada rostro de la captura con `face_distance`. Devuelve `{"id", "nombre"}` si la menor distancia es menor que **0.48**, o `None` si no hay imagen válida, rostro, padrón o coincidencia |

### `database.py` — acceso a SQLite (60 líneas)

- `DB_PATH` apunta a `backend/asistencia.db`.
- `obtener_conexion()` abre una conexión nueva con `row_factory = sqlite3.Row`, para leer columnas por nombre.
- `inicializar_base_datos()` ejecuta `CREATE TABLE IF NOT EXISTS` para las tres tablas; es idempotente.
- También se puede ejecutar directamente (`python src/backend/database.py`) para crear solo la base.

### `crear_admin.py` — usuario administrador inicial (34 líneas)

Script de una sola vez: inicializa las tablas y inserta el usuario `admin` con contraseña `123456` (hash bcrypt) y rol `admin`. Si ya existe, la restricción `UNIQUE` provoca una excepción que el script captura e informa. Importa con `from database import ...`, por lo que debe ejecutarse como script desde su carpeta, no como módulo del paquete (sección 6).

### Archivos de proyecto

- **`__init__.py`:** contiene una función `main()` de plantilla que imprime "Hello from backend!". El script `backend` declarado en `pyproject.toml` apunta a ella y no inicia el servidor.
- **`pyproject.toml`:** nombre `backend` 0.1.0, Python ≥ 3.11, build con `uv_build`. Dependencias: `fastapi`, `uvicorn`, `face-recognition` (y `face-recognition-models` desde GitHub), `setuptools<81`, `opencv-python`, `numpy`, `pydantic`, `passlib[bcrypt]`, `python-jose[cryptography]`, `python-multipart` (necesario para formularios y subida de archivos), `python-dotenv` y `dotenv`.
- **`uv.lock`:** versiones fijadas de todas las dependencias, entre ellas `dlib` 20.0.1, `fastapi` 0.165.0, `uvicorn` 0.55.0 y `opencv-python` 5.1.0.95.
- **`.python-version`:** `3.11`. **`README.md`:** vacío.

## 5. Frontend: archivos

El frontend son cuatro archivos estáticos sin proceso de compilación. Bootstrap 5.3.0 y la tipografía Public Sans se cargan desde CDN, así que el navegador necesita acceso a internet.

### `index.html` — panel principal (114 líneas)

Barra superior con el título y el botón **Cerrar Sesión** (`#btnLogout`), y dos tarjetas en una rejilla de 5 y 7 columnas:

- **Terminal de Verificación (izquierda):** `<video id="videoFeed">` con la cámara, `<canvas id="canvasCapture">` oculto para la captura, botón `#btnCapturar` y contenedor de avisos `#alertaEstado`.
- **Bitácora de Asistencias (derecha):** contador `#contadorRegistros`, tabla con cuerpo `#tablaAsistenciasBody` (nombre del alumno y fecha y hora) y botón `#btnExportar`.

Carga `js/app.js` al final del `<body>`.

### `login.html` — acceso administrativo (83 líneas)

Formulario `#loginForm` con usuario y contraseña, y un bloque `#loginAlerta` para mensajes. Su `<script>` interno tiene su propia constante `API_URL`, envía las credenciales a `/api/login`, guarda el token en `localStorage` con la clave `sige_token` y redirige a `index.html` a los 800 ms.

### `js/app.js` — lógica del panel (253 líneas)

| Bloque | Función |
| --- | --- |
| Guardia de sesión (inicio del archivo) | Si no hay `sige_token` en `localStorage`, redirige a `login.html` antes de cargar nada más |
| `API_URL` | `http://localhost:8000`, escrita en el código |
| `iniciarCamara()` | Pide la cámara con `getUserMedia`; si falla, muestra un aviso y desactiva el botón de captura |
| Manejo de `#loginForm` | Replica el login de `login.html`; en `index.html` no existe ese formulario, por lo que este bloque no se ejecuta |
| `cargarAsistenciasProtegidas()` | Hace `GET /api/asistencias` con el header `Bearer`; ante un 401 borra el token y recarga la página |
| `renderizarTabla()` | Pinta las filas y actualiza el contador "N Registros" |
| `#btnCapturar` (click) | Captura el fotograma, lo envía a `/api/registrar`, muestra el resultado con `mostrarAlerta()` (se oculta a los 5 s) y refresca la bitácora |
| `#btnExportar` | Marcador de posición: muestra un `alert()`; no genera el CSV |
| `#btnLogout` | Borra `sige_token` y redirige a `login.html` |

Al cargar la página se ejecutan `iniciarCamara()` y `cargarAsistenciasProtegidas()`.

### `css/styles.css` — sistema de diseño "Institutional Excellence" (319 líneas)

- **Tokens** en `:root` como variables CSS: rojo institucional (`--primary: #b5000b`), superficies grises, colores de estado (error, éxito, advertencia), tipografía y radios de borde.
- **Componentes:** `.inst-card` (con `-header`, `-title`, `-desc`, `-body`), `.camera-container` (el video se muestra en espejo con `transform: scaleX(-1)`), `.btn-inst-primary` y `.btn-inst-secondary`, `.count-badge`, `.inst-alert` (variantes `.success`, `.error`, `.warning`), `.inst-table` y su contenedor con scroll, `.text-muted-inst`.
- **Responsive:** una regla `@media (max-width: 768px)` reduce márgenes y altura del video y de la tabla.
- **Clases sin uso actual:** `.top-navbar`, `.brand-badge`, `.brand-title`, `.brand-subtitle` y `.status-pill` están definidas pero ningún HTML las usa; la barra de `index.html` usa clases de Bootstrap.

## 6. Guía rápida de despliegue y ejecución

Se necesitan dos procesos: la API en el puerto 8000 y un servidor estático para el frontend. Los comandos se derivaron del código y de `pyproject.toml`; no se ejecutó el sistema para esta documentación.

### Requisitos previos

- Python 3.11 o superior y [uv](https://docs.astral.sh/uv/).
- `git` y acceso a GitHub: `face-recognition-models` se instala desde su repositorio.
- Herramientas de compilación para `dlib`, que suele compilarse al instalar: CMake y un compilador C++. En Debian o Ubuntu: `sudo apt install build-essential cmake python3-dev`. En macOS: `brew install cmake`. En Windows: Visual Studio Build Tools y CMake.
- Una cámara web y un navegador moderno con internet (CDN de Bootstrap y Google Fonts).

### Pasos

1. **Instalar dependencias** desde la carpeta `backend/`:

   ```bash
   cd backend
   uv sync
   ```
2. **Crear el archivo `backend/.env`** con las variables de la tabla siguiente.
3. **Cargar las fotos de referencia** en `fotos_alumnos/` (en la raíz del proyecto, junto a `backend/` y `frontend/`). Un archivo por alumno, con un solo rostro claro y de frente, nombrado `Nombre_Apellido.jpg`.
4. **Crear el administrador** (desde `backend/`; crea también `asistencia.db`):

   ```bash
   uv run python src/backend/crear_admin.py
   ```
5. **Arrancar la API** (desde `backend/`):

   ```bash
   uv run uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
   ```

   Comprobar en `http://localhost:8000/` (estado) y `http://localhost:8000/docs` (Swagger).
6. **Servir el frontend** (en otra terminal):

   ```bash
   cd frontend
   python3 -m http.server 5500
   ```
7. **Abrir** `http://localhost:5500/login.html`, entrar con `admin` / `123456` y permitir el acceso a la cámara.

### Variables de entorno (`backend/.env`)

| Variable | Valor por defecto | Descripción |
| --- | --- | --- |
| `SECRET_KEY` | `fallback_key_insegura` | Clave para firmar los JWT. Definírala siempre; genere una con `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ALGORITHM` | `HS256` | Algoritmo de firma del JWT |
| `ACESS_TOKEN_EXPIRE_MINUTES` | `60` | Vigencia del token en minutos. El código lee este nombre, con "ACESS" mal escrito; con "ACCESS" la variable se ignora |

### Notas de despliegue

- La cámara solo funciona en `localhost` o bajo HTTPS. Para usarlo desde otro equipo hace falta un proxy inverso con certificado (Caddy o Nginx).
- `API_URL` está escrita en `js/app.js` y en `login.html`; si la API no está en `http://localhost:8000`, hay que cambiarla en ambos archivos.
- Cambie la contraseña de `admin` tras el primer acceso y quite `--reload` fuera de desarrollo.
- Respalde `backend/asistencia.db` y `fotos_alumnos/`: son todo el estado del sistema.
- Para ejecutar `crear_admin.py` no use `python -m backend.crear_admin`: fallaría con `No module named 'database'` por su importación directa.

## 7. Observaciones, riesgos y mejoras recomendadas

Lo más urgente: la bitácora de asistencias se puede leer sin iniciar sesión, porque la API nunca valida el JWT que emite. Estos hallazgos salen de leer el código, ordenados por prioridad.

| Prioridad | Hallazgo | Ubicación | Corrección sugerida |
| --- | --- | --- | --- |
| Alta | `GET /api/asistencias` no exige token: `oauth2_schema` está declarado pero sin usar. Cualquiera con la URL ve los nombres y horas de asistencia | `main.py:31`, `main.py:103` | Añadir una dependencia que decodifique el JWT (código abajo) |
| Alta | Contraseña `admin` / `123456` escrita en el script y `SECRET_KEY` con valor por defecto público: sin `.env`, cualquiera puede forjar tokens | `crear_admin.py:17-18`, `main.py:26` | Pedir la contraseña por consola o variable de entorno; hacer que la app falle al arrancar si falta `SECRET_KEY` |
| Alta | El reconocimiento facial no distingue una persona real de una foto impresa o en pantalla; `POST /api/registrar` es público y permite registrar asistencia de un alumno ausente con su foto | `recognizer.py`, `main.py:129` | Detección de vida (parpadeo o movimiento), terminal controlado y autenticación del dispositivo |
| Media | El padrón se vuelve a leer y codificar en cada captura; el tiempo de respuesta crece con cada alumno | `recognizer.py:95` | Cargar las codificaciones una vez al arrancar, guardarlas en memoria y recargarlas solo cuando cambie la carpeta |
| Media | No hay control de duplicados: cada captura inserta una fila nueva, aunque el alumno ya haya registrado hoy | `main.py:158` | Rechazar un segundo registro del mismo alumno dentro de una ventana de tiempo |
| Media | La variable de vigencia se llama `ACESS_TOKEN_EXPIRE_MINUTES`; quien escriba `ACCESS_...` en el `.env` no tendrá efecto | `main.py:28` | Corregir el nombre (y avisar en la documentación del cambio) |
| Media | CORS abierto a todos los orígenes con `allow_credentials=True` | `main.py:41-47` | Restringir `allow_origins` al dominio del frontend |
| Baja | `innerHTML` con el nombre del alumno: si un nombre de archivo contuviera HTML, se interpretaría | `app.js:161` | Usar `textContent` al armar las celdas |
| Baja | La URL de la API y la lógica de login están duplicadas en `login.html` y `app.js` (en `index.html` ese bloque nunca corre) | `app.js:26-100`, `login.html:38-82` | Un solo módulo de configuración y un solo login |
| Baja | `Exportar Reporte (CSV)` solo muestra un `alert()` | `app.js:232` | Implementar la exportación con los datos de la tabla |
| Baja | APIs obsoletas: `@app.on_event("startup")` y `datetime.utcnow()` | `main.py:50`, `main.py:59` | Usar `lifespan` y `datetime.now(timezone.utc)` |
| Baja | Limpieza: `main()` de plantilla en `__init__.py`, dependencia `dotenv` redundante con `python-dotenv`, `README.md` vacío, imports duplicados de `datetime` | `__init__.py`, `pyproject.toml`, `main.py:14,17` | Eliminar o completar |

### Ejemplo de corrección para la bitácora protegida

```python
from jose import JWTError, jwt

def usuario_actual(token: str = Depends(oauth2_schema)):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

@app.get("/api/asistencias")
def obtener_asistencias(usuario: dict = Depends(usuario_actual)):
    ...  # cuerpo actual sin cambios
```

Con esto el frontend ya funciona sin cambios: ante un 401 borra el token y recarga la página, que es el comportamiento que `app.js` ya implementa.

Las fotos y codificaciones faciales son datos biométricos de personas, posiblemente menores de edad. Conviene tener aviso de privacidad y consentimiento de los alumnos o sus tutores, y revisar la normativa de protección de datos aplicable.
