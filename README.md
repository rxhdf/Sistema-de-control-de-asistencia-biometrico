# Documentación Técnica — SIGE Control Biométrico de Asistencia

## 1. Portada y datos del proyecto

SIGE Control Biométrico es una aplicación web que registra la asistencia de los alumnos reconociendo su rostro con la cámara web, y guarda cada registro en una base de datos en la nube. Todo lo marcado como **\[COMPLETAR\]** son datos del equipo que el código no contiene.

| Campo | Dato |
| --- | --- |
| Institución | COBAO Plantel 11, Ejutla de Crespo, Oaxaca |
| Capacitación | Tecnologías de la Información y Comunicación — Programación de computadoras y desarrollo de sistemas |
| Nombre del proyecto | SIGE — Control de Asistencia Biométrico |
| Equipo | \[COMPLETAR\] |
| Docente evaluador | \[COMPLETAR\] |
| Fecha de entrega y exposición | \[COMPLETAR\] |
| Autor del código (según `pyproject.toml`) | Ariel Santiago Canseco Santos |
| Versión del sistema | 1.0.0 (versión de la API) |
| API en producción | `https://sistema-de-control-de-asistencia-biometrico-e5e6e.containers.snapdeploy.app` |

### Integrantes

| Integrante | Rol en el proyecto | Fase que expone |
| --- | --- | --- |
| \[COMPLETAR\] | Desarrollo backend y reconocimiento facial | \[COMPLETAR\] |
| \[COMPLETAR\] | Frontend y diseño | \[COMPLETAR\] |
| \[COMPLETAR\] | Base de datos y pruebas | \[COMPLETAR\] |
| \[COMPLETAR\] | Documentación y presentación | \[COMPLETAR\] |

## 2. Planteamiento del problema y vinculación con el PAEC

El pase de lista en papel consume tiempo de clase, se presta a errores y a que un compañero firme por otro; este sistema lo reemplaza por un registro automático con la cara del alumno y una bitácora que el administrador puede consultar y descargar.

### Problema

En el plantel la asistencia se toma de forma manual. Esto genera tres dificultades: se pierde tiempo de clase en cada sesión, las listas en papel son fáciles de falsear o extraviar, y no hay una bitácora digital para consultar o exportar. **\[COMPLETAR con datos reales del plantel: número de alumnos, minutos que toma pasar lista por grupo, cuántas hojas de papel se usan por semestre. No inventar cifras; medirlas o pedirlas a control escolar.\]**

### Justificación

Un registro biométrico identifica a la persona por su rostro, no por una firma, y guarda la fecha y hora exacta en una base de datos centralizada. El administrador inicia sesión para ver la bitácora y exportarla en CSV.

### Vinculación con la campaña del agua (PAEC)

La rúbrica pide justificar la necesidad del sistema con la campaña del agua, o justificar con solidez otra problemática. Este proyecto no es un sistema sobre el agua en sí, así que la vinculación debe argumentarse con cuidado. Hay dos rutas honestas; el equipo debe elegir y sostener una:

1. **Uso del sistema en la campaña.** El mismo registro biométrico sirve para llevar la asistencia de los alumnos a las actividades de la campaña del agua (talleres, jornadas de limpieza, pláticas) y obtener un reporte CSV de participación. Aquí el sistema es la herramienta de control de la campaña.
2. **Consumo de papel.** Cada pase de lista en papel implica papel, y producirlo consume agua. Sustituirlo por un registro digital reduce ese consumo. Para usar este argumento hay que citar una fuente confiable de cuánta agua requiere producir una hoja y calcular cuántas hojas ahorra el plantel; **\[COMPLETAR con la fuente y el cálculo\]**.

Si el equipo prefiere defender otra problemática (control de asistencia y seguridad escolar), la rúbrica lo permite siempre que se justifique con datos reales. Lo que no conviene es mencionar el agua de forma forzada: el criterio 8 califica más bajo cuando "la vinculación se percibe forzada".

## 3. Requerimientos y alcance del MVP

El MVP cubre seis funciones: iniciar sesión como administrador, dar de alta alumnos con su foto, registrar asistencia con la cámara, ver la bitácora, exportarla a CSV y cerrar sesión. Todas están implementadas en el código.

### Requerimientos funcionales

| Clave | Requerimiento | Dónde se implementa |
| --- | --- | --- |
| RF1 | El administrador inicia sesión con usuario y contraseña y recibe un token JWT | `POST /api/login`, `login.html` |
| RF2 | El administrador registra un alumno con nombre y fotografía; el sistema guarda su codificación facial | `POST /api/alumnos/registrar`, formulario `#formAlumno` |
| RF3 | Cualquier persona frente a la terminal registra su asistencia con la cámara | `POST /api/asistencias/reconocer`, botón `#btnCapturar` |
| RF4 | El sistema muestra la bitácora, la más reciente primero, con contador de registros | `GET /api/asistencias`, tabla `#tablaAsistenciasBody` |
| RF5 | El administrador exporta la bitácora a un archivo CSV | `GET /api/asistencias/exportar`, botón `#btnExportar` |
| RF6 | El administrador cierra sesión | botón `#btnLogout` (borra el token) |

### Requerimientos no funcionales

- **Seguridad:** contraseñas con hash bcrypt, tokens JWT firmados (HS256) con vencimiento de 60 minutos por defecto.
- **Usabilidad:** interfaz de una sola pantalla con avisos de éxito y error.
- **Responsividad:** rejilla Bootstrap de 12 columnas y regla `@media` para pantallas de 768 px o menos.
- **Disponibilidad:** API desplegada en la nube mediante contenedor Docker; los datos viven en Supabase.
- **Portabilidad:** frontend estático sin proceso de compilación.

### Alcance del MVP

| Dentro del MVP | Fuera del MVP (trabajo futuro) |
| --- | --- |
| Reconocimiento facial con una foto de referencia por alumno | Detección de vida (que no se pueda engañar con una foto) |
| Alta de alumnos, bitácora y exportación CSV | Roles distintos al administrador, edición y baja de alumnos |
| Un administrador con token JWT | Reportes por grupo, por fecha o por alumno |
| Registro en tiempo real desde la terminal web | Aplicación móvil y avisos a tutores |

## 4. Arquitectura del sistema

Es una arquitectura cliente-servidor de tres capas: un frontend estático en el navegador, una API en FastAPI que contiene toda la lógica y una base de datos en la nube (Supabase). El servidor no guarda sesiones; la identidad del administrador viaja en un token JWT.

&#91;embedded content: arquitectura · 3 componentes\]

La API es el único componente que habla con Supabase; el navegador solo conoce la URL de la API.

### Tecnologías

| Capa | Tecnología | Función |
| --- | --- | --- |
| Frontend | HTML5, CSS3, Bootstrap 5.3 (CDN), JavaScript sin framework | Terminal de captura, login, bitácora |
| API | FastAPI + Uvicorn (Python) | Endpoints REST, CORS, emisión de JWT |
| Biometría | `face_recognition` (dlib), OpenCV, NumPy, Pillow | Codificar y comparar rostros |
| Base de datos | Supabase (PostgreSQL en la nube) mediante la librería `supabase` | Alumnos, asistencias, usuarios |
| Seguridad | `python-jose` (JWT HS256) y `passlib` con bcrypt | Login del administrador |
| Despliegue | Docker (`python:3.10-slim`) en un contenedor en la nube | Servir la API |

### Flujo A — registrar asistencia

1. El navegador abre la cámara con `getUserMedia` y el usuario pulsa **Registrar Asistencia**.
2. `app.js` dibuja el fotograma en un `<canvas>` oculto, lo voltea (porque el video se muestra en espejo), lo exporta como JPEG de calidad 0.85 y lo envía con `POST /api/asistencias/reconocer`.
3. `main.py` decodifica la imagen con OpenCV y la convierte de BGR a RGB.
4. `recognizer.py` descarga de Supabase todos los alumnos con su `encoding_facial`, detecta el rostro de la captura, calcula su codificación de 128 valores y la compara con `compare_faces` (tolerancia 0.6).
5. Si hay coincidencia, `main.py` inserta en `asistencias` el `alumno_id`, el nombre y la fecha y hora.
6. La API responde con el nombre; el navegador muestra el aviso y recarga la tabla.

### Flujo B — inicio de sesión

1. `login.html` envía `username` y `password` a `POST /api/login`.
2. La API busca el usuario en la tabla `usuarios`, verifica la contraseña contra el hash bcrypt y emite un JWT con `sub`, `rol` y `exp`.
3. El navegador guarda el token en `localStorage` (`sige_token`) y redirige a `index.html`.
4. Las peticiones del administrador envían el token en el encabezado `Authorization: Bearer`.

### Flujo C — alta de un alumno

1. El administrador llena el formulario con nombre y fotografía.
2. `POST /api/alumnos/registrar` exige el token, abre la imagen con Pillow, calcula la codificación facial y la guarda en `alumnos`.
3. Si la foto no tiene rostro, la API responde 400 y no guarda nada.

## 5. Base de datos: DER y tablas

La base de datos vive en Supabase (PostgreSQL en la nube) y tiene tres tablas: `alumnos`, `asistencias` y `usuarios`. Un alumno puede tener muchas asistencias (relación uno a muchos) y `usuarios` es independiente.

&#91;embedded content: diagrama entidad-relación · 3 tablas\]

Las columnas se dedujeron de las consultas del código (`select`, `insert`); **confirmen los tipos exactos en el panel de Supabase antes de entregar el DER final**, porque el código no incluye el script de creación.

### Diccionario de datos

| Tabla | Columna | Tipo probable | Descripción |
| --- | --- | --- | --- |
| `alumnos` | `id` | entero, PK | Identificador del alumno |
| `alumnos` | `nombre_completo` | texto | Nombre que se muestra en la bitácora |
| `alumnos` | `encoding_facial` | JSONB (lista de 128 números) | Vector facial calculado con `face_recognition` |
| `asistencias` | `id` | entero, PK | Identificador del registro |
| `asistencias` | `alumno_id` | entero, FK a `alumnos.id` | Alumno que marcó asistencia |
| `asistencias` | `nombre_alumno` | texto | Copia del nombre para mostrar la bitácora sin hacer un `JOIN` |
| `asistencias` | `fecha_hora` | timestamp | Momento del registro (`datetime.now().isoformat()`) |
| `usuarios` | `id` | entero, PK | Identificador |
| `usuarios` | `username` | texto, único | Nombre de usuario |
| `usuarios` | `password_hash` | texto | Hash bcrypt de la contraseña |
| `usuarios` | `rol` | texto | Rol del usuario; se guarda en el token |

### Normalización

- **1FN:** todos los campos son atómicos; la codificación facial se guarda como un solo valor JSON.
- **2FN y 3FN:** cada columna depende de la clave de su tabla, con una excepción consciente: `asistencias.nombre_alumno` repite el nombre que ya está en `alumnos`. Se hizo para consultar la bitácora con una sola tabla; a cambio, si se corrige un nombre, los registros viejos conservan el anterior. Esta decisión debe poder explicarse en la exposición.

### Operaciones CRUD

| Operación | Implementada | Dónde |
| --- | --- | --- |
| Create | Sí | Alta de alumno (`alumnos`), registro de asistencia (`asistencias`) |
| Read | Sí | Bitácora y exportación CSV; lectura de alumnos para comparar rostros; lectura de `usuarios` en el login |
| Update | No | No hay edición de alumnos |
| Delete | No | No hay baja de alumnos ni de registros |

### Nota sobre el motor de base de datos

La rúbrica menciona MySQL con XAMPP o Laragon. Este proyecto usa PostgreSQL en la nube mediante Supabase; el modelo relacional, las claves y las consultas son equivalentes. Conviene decir en la exposición por qué se eligió (acceso desde la API desplegada, sin instalar un servidor local) y que el mismo DER se puede llevar a MySQL.

## 6. Backend: módulos, API REST y seguridad

El backend es un paquete Python en `backend/src/backend/` con cuatro archivos de código; `main.py` usa a `database.py` y `recognizer.py`, y ambos usan el cliente de Supabase.

### Módulos

| Archivo | Responsabilidad |
| --- | --- |
| `main.py` | Crea la app FastAPI, configura CORS, define los endpoints, el hash de contraseñas y la emisión de tokens |
| `database.py` | Crea el cliente de Supabase con `SUPABASE_URL` y `SUPABASE_KEY`; aún conserva una conexión SQLite local que ya no se usa para las asistencias |
| `recognizer.py` | `identificar_rostros_en_frame()`: baja los alumnos de Supabase, codifica el rostro de la captura y busca coincidencia |
| `crear_admin.py` | Script de una sola vez que inserta el usuario `admin` en Supabase con su contraseña cifrada |

### Endpoints

| Método y ruta | Protegido con token | Entrada | Respuesta |
| --- | --- | --- | --- |
| `GET /` | No | — | Estado del servidor |
| `POST /api/login` | No | Formulario `username`, `password` | `access_token` y `token_type` (401 si son incorrectos) |
| `POST /api/alumnos/registrar` | **Sí** | `nombre_completo` y `file` (foto) | Mensaje de éxito; 400 si no hay rostro |
| `POST /api/asistencias/reconocer` | No (es la terminal) | `file` (captura) | Nombre del alumno y fecha; 400 si no lo reconoce |
| `GET /api/asistencias` | No (ver limitaciones) | — | Lista `nombre_alumno`, `fecha_hora`, la más reciente primero |
| `GET /api/asistencias/exportar` | No (ver limitaciones) | — | Archivo CSV descargable |

FastAPI genera además la documentación interactiva en `/docs` (Swagger), útil para demostrar los endpoints en vivo.

### Algoritmo de reconocimiento

1. La biblioteca `face_recognition` convierte cada rostro en un vector de 128 números (la codificación facial).
2. Al registrar un alumno se guarda su vector en la columna `encoding_facial`.
3. Al marcar asistencia se calcula el vector de la captura y se compara contra todos los guardados; dos rostros se consideran el mismo si su distancia es menor que la tolerancia 0.6.
4. Se devuelve el primer alumno que coincide.

### Seguridad implementada

- Contraseñas guardadas como hash bcrypt, nunca en texto plano.
- JWT firmado con `SECRET_KEY` (HS256) y vencimiento configurable (60 minutos por defecto).
- `POST /api/alumnos/registrar` exige token mediante `OAuth2PasswordBearer`.
- Errores internos devuelven un mensaje genérico y el detalle queda en la consola del servidor.

## 7. Frontend: HTML, CSS y JavaScript

El frontend son cuatro archivos estáticos sin proceso de compilación: `login.html`, `index.html`, `css/styles.css` y `js/app.js`. Bootstrap 5.3 y la tipografía Public Sans se cargan desde CDN.

| Archivo | Contenido |
| --- | --- |
| `login.html` | Formulario de acceso con `<label>`, campos `required` y bloque de alertas; su script envía las credenciales y guarda el token |
| `index.html` | Barra superior con cerrar sesión, tarjeta “Terminal de Verificación” (video, botón, alertas), tarjeta “Bitácora de Asistencias” (tabla, contador, exportar) y formulario “Alta de Nuevo Alumno” |
| `css/styles.css` | Sistema de diseño “Institutional Excellence”: variables CSS (rojo institucional `#b5000b`), componentes `.inst-card`, `.inst-table`, `.inst-alert`, botones y una regla `@media (max-width: 768px)` |
| `js/app.js` | Cámara, captura, llamadas a la API, tabla dinámica, alta de alumnos, exportación CSV y cierre de sesión |

### Criterios de la rúbrica en el frontend

- **HTML5 semántico:** uso de `<nav>`, `<main>`, `<section>`, `<table>` con `<thead>` y `<tbody>`, `lang="es"` y `meta viewport`.
- **Responsividad:** rejilla Bootstrap (`col-lg-5` y `col-lg-7` se apilan en pantallas pequeñas) más la regla `@media` propia.
- **Validación JavaScript:** el alta de alumnos verifica que se haya elegido una foto antes de enviar; los demás campos se validan con el atributo `required` y la cámara desactiva el botón si no hay permiso.
- **Diseño:** paleta institucional roja y grises, tarjetas, avisos de color según el estado (éxito, error, advertencia).

### Detalles de `app.js`

- `iniciarCamara()` pide la cámara con `getUserMedia` y desactiva el botón si el usuario niega el permiso.
- El botón de captura dibuja el video en un `<canvas>` oculto, lo voltea para deshacer el efecto espejo y envía la imagen como `FormData`.
- `cargarAsistenciasProtegidas()` y `renderizarTabla()` llenan la tabla y el contador “N Registros”.
- El botón de exportar descarga el CSV como `Blob` y dispara la descarga con un enlace temporal.
- Un código 401 borra el token y manda al login.

## 8. Manual de usuario

El sistema se usa en dos papeles: la **persona que marca asistencia** frente a la terminal y el **administrador** que gestiona alumnos y consulta la bitácora. Inserten una captura de pantalla en cada paso marcado **\[CAPTURA\]**.

### Para marcar asistencia

1. Abre la página del sistema y permite el acceso a la cámara cuando el navegador lo pida. **\[CAPTURA: aviso de permiso de cámara\]**
2. Colócate de frente a la cámara, con buena luz y sin gorra ni cubrebocas. **\[CAPTURA: terminal con la cámara activa\]**
3. Pulsa **Registrar Asistencia**. El botón dice “Procesando reconocimiento…” mientras la API trabaja.
4. Si te reconoce, aparece “¡Asistencia registrada! Alumno: Nombre” en verde. **\[CAPTURA: aviso de éxito\]**
5. Si no te reconoce, aparece un aviso rojo; acércate, mejora la luz y vuelve a intentar. Si el problema sigue, pide al administrador que registre de nuevo tu foto.

### Para el administrador

1. Abre `login.html`, escribe usuario y contraseña y pulsa **Ingresar al Sistema**. **\[CAPTURA: pantalla de login\]**
2. Si los datos son correctos, aparece “¡Acceso concedido!” y el sistema abre el panel. Si no, aparece “Usuario o contraseña incorrectos”.
3. **Ver la bitácora:** la tabla de la derecha muestra el nombre del alumno y la fecha y hora; el contador indica cuántos registros hay. **\[CAPTURA: bitácora con registros\]**
4. **Dar de alta un alumno:** en “Alta de Nuevo Alumno” escribe el nombre completo, elige una fotografía clara del rostro de frente y pulsa **Registrar en el Sistema**. Debe aparecer un mensaje de éxito. **\[CAPTURA: formulario y mensaje\]**
5. **Exportar:** pulsa **Exportar Reporte (CSV)** y se descarga `bitacora_asistencias.csv`, que se abre en Excel. **\[CAPTURA: archivo descargado\]**
6. **Cerrar sesión:** pulsa el botón rojo **Cerrar Sesión** de la barra superior.

### Problemas frecuentes

| Problema | Causa probable | Solución |
| --- | --- | --- |
| “No se pudo acceder a la cámara web” | El navegador no tiene permiso o la página no es HTTPS/localhost | Permitir la cámara en el navegador |
| “Rostro no reconocido” | Poca luz, rostro de lado o alumno sin registrar | Mejorar la luz, mirar de frente o dar de alta al alumno |
| “No se detectó ningún rostro en la fotografía” | La foto del alta no es clara | Subir otra foto de frente |
| “Error de conexión con el servidor” | La API está apagada o no hay internet | Verificar internet y que la API responda en `/` |
| “Su sesión ha expirado” | El token duró más de 60 minutos | Iniciar sesión de nuevo |

## 9. Instalación, configuración y despliegue

Se necesitan tres cosas: un proyecto en Supabase con las tres tablas, la API corriendo con sus variables de entorno y el frontend apuntando a la URL de esa API. Los comandos salen de leer el código y el `Dockerfile`; no se ejecutaron para esta documentación.

### Variables de entorno (archivo `.env` junto al backend)

| Variable | Obligatoria | Descripción |
| --- | --- | --- |
| `SUPABASE_URL` | Sí | URL del proyecto de Supabase |
| `SUPABASE_KEY` | Sí | Llave de acceso a Supabase; la API no arranca sin ella |
| `SECRET_KEY` | Sí en producción | Firma de los JWT; si falta usa `fallback_key_insegura` |
| `ALGORITHM` | No | Por defecto `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | Vigencia del token; por defecto 60 |

### Pasos locales

1. Crear en Supabase las tablas `alumnos`, `asistencias` y `usuarios` con las columnas del diccionario de datos.
2. Instalar las dependencias de `requirements.txt` (para `dlib` hacen falta CMake y un compilador de C++).
3. Crear el archivo `.env` con las variables de la tabla anterior.
4. Crear el administrador ejecutando `crear_admin.py` desde la carpeta `backend/src/backend/`.
5. Arrancar la API: `uvicorn backend.src.backend.main:app --port 8000` desde la raíz del proyecto, como lo hace el `Dockerfile`.
6. En `login.html` y en `js/app.js` cambiar la constante `API_URL` por `http://localhost:8000` si se prueba en local.
7. Servir el frontend con `python -m http.server 5500` dentro de `frontend/` y abrir `http://localhost:5500/login.html`.

### Despliegue con Docker

El `Dockerfile` usa `python:3.10-slim`, instala CMake y las bibliotecas necesarias para compilar `dlib`, instala `requirements.txt`, copia la carpeta `backend/` y arranca Uvicorn en el puerto que indique la variable `PORT` (8000 por defecto). La API publicada responde en la dirección indicada en la portada; las variables de entorno se configuran en el panel del servicio, no dentro de la imagen.

### Observaciones sobre la configuración

- La cámara solo funciona en `localhost` o con HTTPS.
- La URL de la API está escrita en dos archivos (`login.html` y `app.js`); hay que cambiarla en ambos.
- `requirements.txt` no lista `opencv-python`, pero `main.py` importa `cv2`; si el contenedor falla al arrancar, ese es el primer lugar donde buscar. `pyproject.toml` sí lo incluye.
- El `README.md` que venía en el proyecto describía una versión anterior con SQLite y fotos en carpeta; el código actual usa Supabase, y esta documentación lo reemplaza.

## 10. Pruebas, limitaciones y mejoras

El sistema cumple las seis funciones del MVP, pero tiene limitaciones de seguridad que conviene conocer y declarar: la más importante es que la bitácora y su exportación se pueden pedir a la API sin iniciar sesión.

### Plan de pruebas

La columna “Resultado obtenido” debe llenarla el equipo después de probar cada caso.

| Caso | Resultado esperado (según el código) | Resultado obtenido |
| --- | --- | --- |
| Login con datos correctos | Token, mensaje verde y redirección al panel | \[COMPLETAR\] |
| Login con contraseña incorrecta | Error 401 y aviso rojo | \[COMPLETAR\] |
| Alta de alumno con foto clara | Mensaje de éxito; aparece en `alumnos` | \[COMPLETAR\] |
| Alta con foto sin rostro | Error 400 “No se detectó ningún rostro” | \[COMPLETAR\] |
| Asistencia de alumno registrado | Aviso verde con su nombre; nueva fila en la bitácora | \[COMPLETAR\] |
| Asistencia de persona no registrada | Error 400 “Rostro no reconocido” | \[COMPLETAR\] |
| Cámara denegada | Aviso y botón desactivado | \[COMPLETAR\] |
| Exportar CSV | Descarga `bitacora_asistencias.csv` con todos los registros | \[COMPLETAR\] |
| Token vencido | Mensaje de sesión expirada y regreso al login | \[COMPLETAR\] |

### Limitaciones conocidas

| Prioridad | Limitación | Mejora sugerida |
| --- | --- | --- |
| Alta | `GET /api/asistencias` y `GET /api/asistencias/exportar` no validan el token: el frontend lo envía pero el backend no lo exige, así que cualquiera con la URL puede leer la bitácora | Agregar `Depends(oauth2_scheme)` a ambos endpoints, como ya tiene `registrar_alumno` |
| Alta | El reconocimiento no distingue a una persona de su foto en pantalla o impresa | Detección de vida (parpadeo o movimiento) |
| Alta | `crear_admin.py` guarda la contraseña `123456` en el código y `SECRET_KEY` tiene un valor por defecto público | Pedir la contraseña al ejecutar el script y exigir `SECRET_KEY` al arrancar |
| Media | `recognizer.py` toma la primera coincidencia con tolerancia 0.6, no la más cercana; con muchos alumnos puede confundir a dos personas parecidas | Usar `face_distance`, elegir la mínima y bajar la tolerancia a 0.5 |
| Media | Cada captura descarga todos los alumnos de Supabase | Cargar los vectores una vez en memoria y refrescarlos cuando haya altas |
| Media | No hay control de duplicados: cada pulsación inserta una fila nueva | Rechazar un segundo registro del mismo alumno en una ventana de tiempo |
| Media | CORS abierto a cualquier origen (`allow_origins=["*"]`) | Limitar al dominio del frontend |
| Baja | La tabla usa `innerHTML` con el nombre del alumno | Usar `textContent` |
| Baja | Falta Update y Delete de alumnos y registros | Agregar edición y baja |
| Baja | `requirements.txt` no incluye `opencv-python`, el `Dockerfile` usa Python 3.10 y `pyproject.toml` pide 3.11; `database.py` conserva código SQLite que ya no se usa | Unificar dependencias y limpiar |

### Privacidad

Las fotos y codificaciones faciales son datos biométricos, y los alumnos pueden ser menores de edad. Antes de usar el sistema con alumnos reales hace falta un aviso de privacidad y el consentimiento de ellos o de sus tutores.

## 11. Bitácora de trabajo en equipo y conclusiones

La rúbrica pide una bitácora de trabajo en equipo; el código no la contiene, así que esta tabla debe llenarla el equipo con lo que realmente hizo cada quien. Las fechas del código (noviembre de 2026) sirven de referencia.

### Bitácora

| Fecha | Actividad | Responsable | Resultado |
| --- | --- | --- | --- |
| \[COMPLETAR\] | Definición del problema y alcance | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Diseño de la interfaz y estilos | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Base de datos en Supabase | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | API y reconocimiento facial | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Login y seguridad con JWT | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Despliegue con Docker | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Pruebas y correcciones | \[COMPLETAR\] | \[COMPLETAR\] |
| \[COMPLETAR\] | Documentación y preparación de la exposición | \[COMPLETAR\] | \[COMPLETAR\] |

### Conclusiones

El proyecto logró un sistema completo y funcional: un frontend responsivo, una API protegida con JWT, una base de datos en la nube y un motor de reconocimiento facial que identifica a un alumno a partir de una foto de cámara web. Con él se aprendió a conectar capas independientes por medio de una API REST, a guardar contraseñas con hash y a representar un rostro como un vector numérico que se puede comparar.

También dejó claro que un MVP funcional no es lo mismo que un sistema seguro: la protección de los endpoints de lectura, la detección de vida y el aviso de privacidad son los siguientes pasos antes de usarlo con alumnos reales.

**\[COMPLETAR\]** Cada integrante puede agregar aquí una conclusión personal de lo que aprendió en su fase.

### Referencias

- Documentación de FastAPI: fastapi.tiangolo.com
- Biblioteca `face_recognition`: github.com/ageitgey/face\_recognition
- Documentación de Supabase: supabase.com/docs
- Bootstrap 5.3: getbootstrap.com
