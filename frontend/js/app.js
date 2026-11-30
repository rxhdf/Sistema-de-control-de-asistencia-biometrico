/* ==========================================================================
   Proyecto: Control Biométrico
   Sistema de Diseño: Institutional Excellence
   Archivo: app.js
   Propósito: Control de cámara, reconocimiento, login JWT y bitácora protegida
   Fecha: Noviembre 2026
   ========================================================================== */

// Al inicio absoluto de app.js (antes de cargar la cámara o la tabla)
const tokenActual = localStorage.getItem("sige_token");
if (!tokenActual && window.location.pathname.includes("dashboard.html")) {
    window.location.href = "login.html"; // Si no hay token y está en el panel, fuera de aquí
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

    // Referencia de Registro de Alumnos
    const formAlumno = document.getElementById("formAlumno");

    // URL base de la API de FastAPI
    const API_URL = "[https://sistema-de-control-de-asistencia-biometrico-e5e6e.containers.snapdeploy.app](https://sistema-de-control-de-asistencia-biometrico-e5e6e.containers.snapdeploy.app)";

    // ==========================================
    // 1. CONTROL DE CÁMARA WEB
    // ==========================================
    async function iniciarCamara() {
        if (!videoFeed) return; // Si no hay elemento de video en esta vista, omitir
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" } 
            });
            videoFeed.srcObject = stream;
        } catch (error) {
            console.error("Error al acceder a la cámara:", error);
            mostrarAlerta("No se pudo acceder a la cámara web. Verifique los permisos del navegador.", "error");
            if (btnCapturar) btnCapturar.disabled = true;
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
                    localStorage.setItem("sige_token", data.access_token);
                    mostrarAlertaLogin("¡Acceso concedido! Sesión iniciada.", "success");
                    
                    setTimeout(() => {
                        window.location.href = "index.html"; // O redirigir al panel principal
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
        if (!tablaAsistenciasBody) return; // Si no existe la tabla en esta vista, omitir

        const token = localStorage.getItem("sige_token");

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
                    "Authorization": `Bearer ${token}`
                }
            });

            if (response.status === 401) {
                alert("Su sesión ha expirado. Por favor, vuelva a iniciar sesión.");
                localStorage.removeItem("sige_token");
                window.location.href = "login.html";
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
        if (contadorRegistros) contadorRegistros.textContent = `${asistencias.length} Registros`;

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
    // 4. CAPTURA Y REGISTRO BIOMÉTRICO (ASISTENCIA)
    // ==========================================
    function mostrarAlerta(mensaje, tipo) {
        if (!alertaEstado) return;
        alertaEstado.textContent = mensaje;
        alertaEstado.className = `inst-alert ${tipo}`;
        alertaEstado.classList.remove("d-none");

        setTimeout(() => {
            alertaEstado.classList.add("d-none");
        }, 5000);
    }

    if (btnCapturar) {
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

                    const response = await fetch(`${API_URL}/api/asistencias/reconocer`, {
                        method: "POST",
                        body: formData
                    });

                    const resultado = await response.json();

                    if (response.ok) {
                        mostrarAlerta(`¡Asistencia registrada! Alumno: ${resultado.nombre_alumno}`, "success");
                        cargarAsistenciasProtegidas(); // Refrescar la tabla en tiempo real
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
    }

    // ==========================================
    // 5. REGISTRO DE NUEVOS ALUMNOS
    // ==========================================
    if (formAlumno) {
        formAlumno.addEventListener("submit", async (e) => {
            e.preventDefault();
            const token = localStorage.getItem("sige_token");
            const nombre = document.getElementById("nombreAlumno").value;
            const fotoInput = document.getElementById("fotoAlumno");

            if (!fotoInput || fotoInput.files.length === 0) {
                alert("Por favor seleccione una fotografía.");
                return;
            }

            const foto = fotoInput.files[0];
            const formData = new FormData();
            formData.append("nombre_completo", nombre);
            formData.append("file", foto);

            try {
                const response = await fetch(`${API_URL}/api/alumnos/registrar`, {
                    method: "POST",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    },
                    body: formData
                });

                const resultado = await response.json();
                if (response.ok) {
                    alert(resultado.mensaje);
                    formAlumno.reset();
                } else {
                    alert("Error: " + (resultado.detail || "No se pudo registrar el alumno."));
                }
            } catch (error) {
                console.error("Error de red:", error);
                alert("No se pudo conectar con el servidor.");
            }
        });
    }

    // ==========================================
    // 6. BOTONES ADICIONALES (EXPORTAR Y LOGOUT)
    // ==========================================
    // ==========================================
    // EXPORTAR BITÁCORA A CSV
    // ==========================================
    if (btnExportar) {
        btnExportar.addEventListener("click", async () => {
            const token = localStorage.getItem("sige_token");

            try {
                btnExportar.textContent = "Generando CSV...";
                btnExportar.disabled = true;

                const response = await fetch(`${API_URL}/api/asistencias/exportar`, {
                    method: "GET",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                });

                if (response.status === 401) {
                    alert("Su sesión ha expirado. Por favor, vuelva a iniciar sesión.");
                    window.location.href = "login.html";
                    return;
                }

                if (!response.ok) throw new Error("No se pudo generar el archivo CSV.");

                // Convertir la respuesta del servidor en un objeto Blob (archivo virtual)
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                
                // Crear un enlace temporal invisible para disparar la descarga automática
                const a = document.createElement("a");
                a.href = url;
                a.download = "bitacora_asistencias.csv";
                document.body.appendChild(a);
                a.click();
                
                // Limpiar el objeto del DOM
                a.remove();
                window.URL.revokeObjectURL(url);

            } catch (error) {
                console.error("Error al exportar:", error);
                alert("Ocurrió un error al intentar descargar el archivo CSV.");
            } finally {
                btnExportar.textContent = "Exportar CSV"; // O el texto original de tu botón
                btnExportar.disabled = false;
            }
        });
    }

    const btnLogout = document.getElementById("btnLogout");
    if (btnLogout) {
        btnLogout.addEventListener("click", () => {
            localStorage.removeItem("sige_token");
            window.location.href = "login.html";
        });
    }

    // --- Inicialización al cargar la página ---
    iniciarCamara();
    cargarAsistenciasProtegidas();
});