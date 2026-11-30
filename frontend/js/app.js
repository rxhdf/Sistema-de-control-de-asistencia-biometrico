/* ==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: app.js
   Propósito: Control de cámara, reconocimiento, login JWT y bitácora protegida
   Fecha: Noviembre 2026
   ========================================================================== */

// Al inicio absoluto de app.js (antes de cargar la cámara o la tabla)
const token = localStorage.getItem("sige_token");
if (!token) {
    window.location.href = "login.html"; // Si no hay token, fuera de aquí
}

document.addEventListener("DOMContentLoaded", () => {
    // --- Referencias del DOM ---
    const videoFeed = document.getElementById("videoFeed");
    const canvasCapture = document.getElementById("canvasCapture");
    const btnCapturar = document.getElementById("btnCapturar");
    const alertaEstado = document.getElementById("alertaEstado");
    const tablaAsistenciasBody = document.getElementById("tablaAsistenciasBody");
    const contadorRegistros = document.getElementById("contadorRegistros");
    const btnExportar = document.getElementById("btnExportar");

    // Referencias de Login
    const loginForm = document.getElementById("loginForm");
    const loginAlerta = document.getElementById("loginAlerta");
    const seccionLogin = document.getElementById("seccionLogin");

    // URL base de la API de FastAPI
    const API_URL = "http://localhost:8000";

    // ==========================================
    // 1. CONTROL DE CÁMARA WEB
    // ==========================================
    async function iniciarCamara() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" } 
            });
            videoFeed.srcObject = stream;
        } catch (error) {
            console.error("Error al acceder a la cámara:", error);
            mostrarAlerta("No se pudo acceder a la cámara web. Verifique los permisos del navegador.", "error");
            btnCapturar.disabled = true;
        }
    }

    // ==========================================
    // 2. SISTEMA DE LOGIN Y JWT
    // ==========================================
    if (loginForm) {
        loginForm.addEventListener("submit", async (e) => {
            e.preventDefault();

            const usernameInput = document.getElementById("username").value;
            const passwordInput = document.getElementById("password").value;

            // FastAPI requiere URLSearchParams para OAuth2PasswordRequestForm
            const formData = new URLSearchParams();
            formData.append("username", usernameInput);
            formData.append("password", passwordInput);

            try {
                const response = await fetch(`${API_URL}/api/login`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded"
                    },
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    // Guardar el Token JWT en el navegador
                    localStorage.setItem("sige_token", data.access_token);
                    mostrarAlertaLogin("¡Acceso concedido! Sesión iniciada.", "success");
                    
                    setTimeout(() => {
                        if (seccionLogin) seccionLogin.style.display = "none";
                        cargarAsistenciasProtegidas(); // Recargar datos con autenticación
                    }, 1000);

                } else {
                    mostrarAlertaLogin(data.detail || "Usuario o contraseña incorrectos.", "error");
                }
            } catch (error) {
                console.error("Error de conexión en login:", error);
                mostrarAlertaLogin("No se pudo conectar con el servidor de autenticación.", "error");
            }
        });
    }

    function mostrarAlertaLogin(mensaje, tipo) {
        if (!loginAlerta) return;
        loginAlerta.textContent = mensaje;
        loginAlerta.className = `inst-alert ${tipo}`;
        loginAlerta.classList.remove("d-none");
    }

    // ==========================================
    // 3. BITÁCORA PROTEGIDA CON TOKEN JWT
    // ==========================================
    async function cargarAsistenciasProtegidas() {
        const token = localStorage.getItem("sige_token");

        // Si no hay token, puedes decidir si ocultar la tabla o pedir login
        if (!token) {
            tablaAsistenciasBody.innerHTML = `
                <tr>
                    <td colspan="2" class="text-center py-4 text-muted-inst">
                        Inicie sesión como administrador para ver la bitácora completa.
                    </td>
                </tr>
            `;
            return;
        }

        try {
            const response = await fetch(`${API_URL}/api/asistencias`, {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}` // Envío del token JWT
                }
            });

            if (response.status === 401) {
                alert("Su sesión ha expirado. Por favor, vuelva a iniciar sesión.");
                localStorage.removeItem("sige_token");
                location.reload();
                return;
            }

            if (!response.ok) throw new Error("Error al obtener la bitácora");
            
            const asistencias = await response.json();
            renderizarTabla(asistencias);
        } catch (error) {
            console.log("Error al cargar asistencias protegidas:", error);
        }
    }

    function renderizarTabla(asistencias) {
        tablaAsistenciasBody.innerHTML = "";
        contadorRegistros.textContent = `${asistencias.length} Registros`;

        if (asistencias.length === 0) {
            tablaAsistenciasBody.innerHTML = `
                <tr>
                    <td colspan="2" class="text-center py-5 text-muted-inst">
                        No hay registros de asistencia todavía.
                    </td>
                </tr>
            `;
            return;
        }

        asistencias.forEach(item => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td class="fw-semibold">${item.nombre_alumno}</td>
                <td class="text-end text-muted-inst">${item.fecha_hora}</td>
            `;
            tablaAsistenciasBody.appendChild(tr);
        });
    }

    // ==========================================
    // 4. CAPTURA Y REGISTRO BIOMÉTRICO
    // ==========================================
    function mostrarAlerta(mensaje, tipo) {
        alertaEstado.textContent = mensaje;
        alertaEstado.className = `inst-alert ${tipo}`;
        alertaEstado.classList.remove("d-none");

        setTimeout(() => {
            alertaEstado.classList.add("d-none");
        }, 5000);
    }

    btnCapturar.addEventListener("click", async () => {
        if (!videoFeed.srcObject) {
            mostrarAlerta("La cámara no está activa.", "warning");
            return;
        }

        btnCapturar.disabled = true;
        btnCapturar.textContent = "Procesando reconocimiento...";

        try {
            canvasCapture.width = videoFeed.videoWidth;
            canvasCapture.height = videoFeed.videoHeight;
            const context = canvasCapture.getContext("2d");
            
            context.translate(canvasCapture.width, 0);
            context.scale(-1, 1);
            context.drawImage(videoFeed, 0, 0, canvasCapture.width, canvasCapture.height);

            canvasCapture.toBlob(async (blob) => {
                if (!blob) throw new Error("No se pudo generar la imagen de captura.");

                const formData = new FormData();
                formData.append("file", blob, "captura.jpg");

                const response = await fetch(`${API_URL}/api/registrar`, {
                    method: "POST",
                    body: formData
                });

                const resultado = await response.json();

                if (response.ok) {
                    mostrarAlerta(`¡Asistencia registrada! Alumno: ${resultado.nombre_alumno}`, "success");
                    cargarAsistenciasProtegidas(); // Refrescar la tabla si el usuario tiene sesión activa
                } else {
                    mostrarAlerta(resultado.detail || "Rostro no reconocido en el padrón biométrico.", "error");
                }

                btnCapturar.disabled = false;
                btnCapturar.textContent = "Registrar Asistencia";
            }, "image/jpeg", 0.85);

        } catch (error) {
            console.error("Error en la captura o envío:", error);
            mostrarAlerta("Ocurrió un error de comunicación con el servidor backend.", "error");
            btnCapturar.disabled = false;
            btnCapturar.textContent = "Registrar Asistencia";
        }
    });

    // Botón de exportación
    if (btnExportar) {
        btnExportar.addEventListener("click", () => {
            alert("La función de exportación generará un archivo CSV con la bitácora actual.");
        });
    }
    // Botón de cierre de sesión
    // Manejo del Botón de Logout
    const btnLogout = document.getElementById("btnLogout");

    if (btnLogout) {
        btnLogout.addEventListener("click", () => {
            // Eliminar el token JWT almacenado
            localStorage.removeItem("sige_token");
            
            // Redirigir inmediatamente a la pantalla de login
            window.location.href = "login.html";
        });
    }
    // --- Inicialización al cargar la página ---
    iniciarCamara();
    cargarAsistenciasProtegidas();
});