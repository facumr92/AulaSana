// AulaSana — Lógica de la Aplicación Frontend

// --- Estado Global de la App ---
let userState = null;
let classrooms = [];
let inspections = [];
let activeFilters = {
    search: '',
    type: 'all'
};

// --- Al cargar el DOM ---
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

// --- Inicialización ---
function initApp() {
    setCurrentDate();
    checkAuthSession();
    setupEventListeners();
}

// --- Comprobar Sesión de Profesor ---
async function checkAuthSession() {
    try {
        const response = await fetch('/api/auth/me');
        if (!response.ok) throw new Error('Error de conexión');
        const data = await response.json();
        
        if (data.user) {
            userState = data.user;
            showDashboardView();
        } else {
            userState = null;
            showAuthView();
        }
    } catch (error) {
        console.error('Error al comprobar sesión:', error);
        showAuthView();
    }
}

// --- Cambiar Vistas ---
function showAuthView() {
    document.getElementById('auth-view-container').classList.remove('hidden');
    document.getElementById('dashboard-view-container').classList.add('hidden');
    updateHeaderSession(null);
}

function showDashboardView() {
    document.getElementById('auth-view-container').classList.add('hidden');
    document.getElementById('dashboard-view-container').classList.remove('hidden');
    updateHeaderSession(userState);
    
    // Cargar datos del sistema
    fetchClassrooms();
    fetchInspections();
    fetchStats();
}

// Actualiza el perfil del profesor en la cabecera
function updateHeaderSession(user) {
    const container = document.getElementById('auth-header-actions');
    if (!container) return;
    
    const dateText = `<span class="date-badge"><i class="fa-regular fa-calendar-days"></i> <span>${document.getElementById('header-date').textContent}</span></span>`;
    
    if (user) {
        container.innerHTML = `
            <div class="user-profile-header">
                <span class="user-name-tag"><i class="fa-solid fa-user-tie"></i> Prof. ${escapeHTML(user.name)}</span>
                <button class="btn-logout" id="btn-logout-click">Cerrar Sesión</button>
            </div>
            ${dateText}
        `;
        document.getElementById('btn-logout-click').addEventListener('click', handleLogout);
    } else {
        container.innerHTML = `
            <span class="date-badge"><i class="fa-regular fa-calendar-days"></i> <span>${document.getElementById('header-date').textContent}</span></span>
        `;
    }
}

// --- Configuración de Event Listeners ---
function setupEventListeners() {
    // Pestanas de Login / Registro
    const tabLogin = document.getElementById('tab-login-btn');
    const tabRegister = document.getElementById('tab-register-btn');
    const formLogin = document.getElementById('login-form');
    const formRegister = document.getElementById('register-form');
    
    tabLogin.addEventListener('click', () => {
        tabLogin.classList.add('active');
        tabRegister.classList.remove('active');
        formLogin.classList.add('active-form');
        formRegister.classList.remove('active-form');
    });
    
    tabRegister.addEventListener('click', () => {
        tabRegister.classList.add('active');
        tabLogin.classList.remove('active');
        formRegister.classList.add('active-form');
        formLogin.classList.remove('active-form');
    });
    
    // Submit Formularios de Autenticación
    formLogin.addEventListener('submit', handleLoginSubmit);
    formRegister.addEventListener('submit', handleRegisterSubmit);
    
    // Formulario de Registro de Salón
    document.getElementById('add-room-form').addEventListener('submit', handleAddRoomSubmit);
    
    // Selección de salón en Inspección (Checklist Dinámico)
    const roomSelect = document.getElementById('inspection-room-select');
    roomSelect.addEventListener('change', (e) => {
        const roomId = parseInt(e.target.value);
        const room = classrooms.find(c => c.id === roomId);
        if (room) {
            renderDynamicChecklist(room.room_type);
        } else {
            renderDynamicChecklist(null);
        }
    });
    
    // Formulario de Reporte de Inspección
    document.getElementById('add-inspection-form').addEventListener('submit', handleInspectionSubmit);
    
    // Filtros del historial
    const searchInput = document.getElementById('inspection-search-input');
    searchInput.addEventListener('input', (e) => {
        activeFilters.search = e.target.value.trim().toLowerCase();
        filterAndRenderInspections();
    });
    
    const filterType = document.getElementById('inspection-filter-type');
    filterType.addEventListener('change', (e) => {
        activeFilters.type = e.target.value;
        filterAndRenderInspections();
    });
}

// --- Manejadores de Autenticación ---

async function handleLoginSubmit(e) {
    e.preventDefault();
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Credenciales incorrectas');
        }
        
        const user = await response.json();
        userState = user;
        e.target.reset();
        showDashboardView();
    } catch (error) {
        alert(error.message);
    }
}

async function handleRegisterSubmit(e) {
    e.preventDefault();
    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, email, password })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Error al registrarse');
        }
        
        const user = await response.json();
        userState = user;
        e.target.reset();
        showDashboardView();
    } catch (error) {
        alert(error.message);
    }
}

async function handleLogout() {
    try {
        const response = await fetch('/api/auth/logout', { method: 'POST' });
        if (response.ok) {
            userState = null;
            showAuthView();
        }
    } catch (error) {
        console.error('Error al cerrar sesión:', error);
    }
}

// --- Manejadores de Negocio ---

// Cargar Salones
async function fetchClassrooms() {
    try {
        const response = await fetch('/api/classrooms');
        if (!response.ok) throw new Error('Error al obtener salones');
        classrooms = await response.json();
        
        populateRoomSelect();
        renderClassrooms();
    } catch (error) {
        console.error(error);
    }
}

// Cargar Inspecciones
async function fetchInspections() {
    try {
        const response = await fetch('/api/inspections');
        if (!response.ok) throw new Error('Error al obtener el historial');
        inspections = await response.json();
        filterAndRenderInspections();
    } catch (error) {
        console.error(error);
    }
}

// Cargar Estadísticas
async function fetchStats() {
    try {
        const response = await fetch('/api/dashboard/stats');
        if (!response.ok) throw new Error('Error de estadísticas');
        const stats = await response.json();
        updateStatsDashboard(stats);
    } catch (error) {
        console.error(error);
    }
}

// Registrar Salón
async function handleAddRoomSubmit(e) {
    e.preventDefault();
    const name = document.getElementById('room-name').value;
    const room_type = document.getElementById('room-type').value;
    
    try {
        const response = await fetch('/api/classrooms', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, room_type })
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Error al guardar el salón');
        }
        
        e.target.reset();
        await fetchClassrooms();
        await fetchStats();
    } catch (error) {
        alert(error.message);
    }
}

// Renderiza el Checklist Dinámico según el tipo de aula
function renderDynamicChecklist(roomType) {
    const container = document.getElementById('dynamic-checklist-container');
    if (!container) return;
    
    if (roomType === 'Informática') {
        container.innerHTML = `
            <div class="checklist-title"><i class="fa-solid fa-desktop"></i> Control de Informática</div>
            <div class="checklist-grid">
                <div class="form-row">
                    <div class="form-group">
                        <label for="ins-mouses">Cantidad de Mouse <span class="required">*</span></label>
                        <input type="number" id="ins-mouses" name="mouse_count" min="0" value="0" required>
                    </div>
                    <div class="form-group">
                        <label for="ins-keyboards">Cantidad de Teclados <span class="required">*</span></label>
                        <input type="number" id="ins-keyboards" name="keyboard_count" min="0" value="0" required>
                    </div>
                </div>
                <label class="checklist-item">
                    <input type="checkbox" id="ins-equipment-ok" name="equipment_ok" class="custom-checkbox" checked>
                    <span>Funcionamiento general de equipos</span>
                </label>
                <div class="form-group">
                    <label for="ins-pc-status">Estado de las PCs (ej. pantallas, CPU)</label>
                    <input type="text" id="ins-pc-status" name="pc_status" placeholder="Ej. Todas operativas, 2 con mouse dañado">
                </div>
            </div>
        `;
    } else if (roomType === 'Teórico') {
        container.innerHTML = `
            <div class="checklist-title"><i class="fa-solid fa-chalkboard"></i> Control de Aula Teórica</div>
            <div class="checklist-grid">
                <label class="checklist-item">
                    <input type="checkbox" id="ins-cables-ok" name="cables_ok" class="custom-checkbox" checked>
                    <span>Cables ordenados y en buen estado</span>
                </label>
                <label class="checklist-item">
                    <input type="checkbox" id="ins-projector-ok" name="projector_ok" class="custom-checkbox" checked>
                    <span>Proyector funcionando correctamente</span>
                </label>
                <label class="checklist-item">
                    <input type="checkbox" id="ins-whiteboard-ok" name="whiteboard_ok" class="custom-checkbox" checked>
                    <span>Pizarra limpia y en buen estado</span>
                </label>
            </div>
        `;
    } else {
        container.innerHTML = `
            <div class="checklist-placeholder">
                <p><i class="fa-solid fa-arrow-pointer"></i> Seleccione un salón para ver su checklist correspondiente.</p>
            </div>
        `;
    }
}

// Llenar selectores del formulario de inspección
function populateRoomSelect() {
    const select = document.getElementById('inspection-room-select');
    if (!select) return;
    
    select.innerHTML = '<option value="" disabled selected>Seleccione un salón...</option>';
    
    if (classrooms.length === 0) {
        select.innerHTML = '<option value="" disabled>Cargue salones primero</option>';
        return;
    }
    
    classrooms.forEach(c => {
        const option = document.createElement('option');
        option.value = c.id;
        option.textContent = `${c.name} (${c.room_type})`;
        select.appendChild(option);
    });
}

// Guardar Inspección
async function handleInspectionSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const roomId = parseInt(document.getElementById('inspection-room-select').value);
    const room = classrooms.find(c => c.id === roomId);
    
    if (!room) {
        alert('Por favor, seleccione un salón válido.');
        return;
    }
    
    const cleanliness = document.getElementById('ins-cleanliness').value;
    const order_found = document.getElementById('ins-order').value;
    const comments = document.getElementById('ins-comments').value;
    
    const payload = {
        classroom_id: roomId,
        cleanliness,
        order_found,
        comments
    };
    
    // Obtener campos dinámicos
    if (room.room_type === 'Informática') {
        payload.mouse_count = parseInt(document.getElementById('ins-mouses').value);
        payload.keyboard_count = parseInt(document.getElementById('ins-keyboards').value);
        payload.equipment_ok = document.getElementById('ins-equipment-ok').checked;
        payload.pc_status = document.getElementById('ins-pc-status').value;
    } else if (room.room_type === 'Teórico') {
        payload.cables_ok = document.getElementById('ins-cables-ok').checked;
        payload.projector_ok = document.getElementById('ins-projector-ok').checked;
        payload.whiteboard_ok = document.getElementById('ins-whiteboard-ok').checked;
    }
    
    const submitBtn = document.getElementById('btn-submit-inspection');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Guardando...';
    
    try {
        const response = await fetch('/api/inspections', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.error || 'Error al guardar inspección');
        }
        
        form.reset();
        renderDynamicChecklist(null); // Limpiar checklist
        
        await fetchClassrooms();
        await fetchInspections();
        await fetchStats();
    } catch (error) {
        alert(error.message);
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i class="fa-solid fa-check-double"></i> Guardar Reporte';
    }
}

// Renderizar Cuadrícula de Salones
function renderClassrooms() {
    const container = document.getElementById('classrooms-grid-container');
    if (!container) return;
    
    if (classrooms.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon"><i class="fa-solid fa-circle-info"></i></div>
                <h3>Sin Salones</h3>
                <p>Aún no hay salones registrados. Rellene el formulario para cargar el primero.</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = '';
    
    classrooms.forEach(c => {
        const card = document.createElement('article');
        card.className = 'room-card';
        
        const typeIcon = c.room_type === 'Informática' ? '💻' : '📖';
        
        // Contenido del último reporte
        let statusHTML = `
            <div class="room-status-indicator" style="grid-template-columns: 1fr;">
                <div class="status-label-group">
                    <span class="status-label-title">Último Reporte</span>
                    <span style="color: var(--text-muted); font-style: italic;">Sin reportar</span>
                </div>
            </div>
        `;
        
        if (c.last_status) {
            statusHTML = `
                <div class="room-status-indicator">
                    <div class="status-label-group">
                        <span class="status-label-title">Limpieza</span>
                        <span class="status-badge status-${c.last_status.cleanliness}">
                            <i class="fa-solid fa-circle" style="font-size: 8px;"></i> ${c.last_status.cleanliness}
                        </span>
                    </div>
                    <div class="status-label-group">
                        <span class="status-label-title">Orden</span>
                        <span class="status-badge status-${c.last_status.order_found}">
                            <i class="fa-solid fa-circle" style="font-size: 8px;"></i> ${c.last_status.order_found}
                        </span>
                    </div>
                </div>
            `;
        }
        
        const commentsText = c.last_status && c.last_status.comments 
            ? escapeHTML(c.last_status.comments) 
            : 'Sin observaciones adicionales.';
            
        card.innerHTML = `
            <div class="room-header">
                <h3 class="room-title">${escapeHTML(c.name)}</h3>
                <span class="room-badge">${typeIcon} ${c.room_type}</span>
            </div>
            ${statusHTML}
            <div class="room-comments-preview" title="${commentsText}">
                <strong>Obs:</strong> ${commentsText}
            </div>
            <button class="btn-card-action" data-id="${c.id}"><i class="fa-solid fa-clipboard-check"></i> Inspeccionar</button>
        `;
        
        // Agregar botón de inspección rápida
        card.querySelector('.btn-card-action').addEventListener('click', () => {
            const select = document.getElementById('inspection-room-select');
            select.value = c.id;
            // Desencadenar el evento de cambio
            select.dispatchEvent(new Event('change'));
            
            // Scroll suave hasta el formulario de inspección
            document.getElementById('add-inspection-panel').scrollIntoView({ behavior: 'smooth' });
        });
        
        container.appendChild(card);
    });
}

// Filtrar y Renderizar Historial de Reportes
function filterAndRenderInspections() {
    const container = document.getElementById('inspections-list-container');
    if (!container) return;
    
    // Aplicar filtros locales en memoria
    const filtered = inspections.filter(ins => {
        const matchesSearch = ins.classroom_name.toLowerCase().includes(activeFilters.search);
        const matchesType = activeFilters.type === 'all' || ins.room_type === activeFilters.type;
        return matchesSearch && matchesType;
    });
    
    if (filtered.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon"><i class="fa-solid fa-folder-open"></i></div>
                <h3>Sin reportes</h3>
                <p>No se encontraron registros que coincidan con la búsqueda.</p>
            </div>
        `;
        return;
    }
    
    container.innerHTML = '';
    
    filtered.forEach(ins => {
        const card = document.createElement('article');
        card.className = 'inspection-card';
        
        const typeIcon = ins.room_type === 'Informática' ? '💻' : '📖';
        
        // Crear desglose del checklist
        let checklistHTML = '';
        if (ins.room_type === 'Informática') {
            checklistHTML = `
                <div class="inspection-checklist-results">
                    <div class="result-item ${ins.equipment_ok ? 'ok' : 'fail'}">
                        <i class="fa-solid ${ins.equipment_ok ? 'fa-circle-check' : 'fa-circle-xmark'}"></i> Equipos: ${ins.equipment_ok ? 'OK' : 'Fallo'}
                    </div>
                    <div class="result-item">
                        <i class="fa-solid fa-mouse"></i> Mouse: ${ins.mouse_count}
                    </div>
                    <div class="result-item">
                        <i class="fa-solid fa-keyboard"></i> Teclados: ${ins.keyboard_count}
                    </div>
                    ${ins.pc_status ? `<div class="result-item" style="grid-column: 1 / -1;"><i class="fa-solid fa-circle-info"></i> ${escapeHTML(ins.pc_status)}</div>` : ''}
                </div>
            `;
        } else if (ins.room_type === 'Teórico') {
            checklistHTML = `
                <div class="inspection-checklist-results">
                    <div class="result-item ${ins.cables_ok ? 'ok' : 'fail'}">
                        <i class="fa-solid ${ins.cables_ok ? 'fa-circle-check' : 'fa-circle-xmark'}"></i> Cables: ${ins.cables_ok ? 'OK' : 'Fallo'}
                    </div>
                    <div class="result-item ${ins.projector_ok ? 'ok' : 'fail'}">
                        <i class="fa-solid ${ins.projector_ok ? 'fa-circle-check' : 'fa-circle-xmark'}"></i> Proyector: ${ins.projector_ok ? 'OK' : 'Fallo'}
                    </div>
                    <div class="result-item ${ins.whiteboard_ok ? 'ok' : 'fail'}">
                        <i class="fa-solid ${ins.whiteboard_ok ? 'fa-circle-check' : 'fa-circle-xmark'}"></i> Pizarra: ${ins.whiteboard_ok ? 'OK' : 'Fallo'}
                    </div>
                </div>
            `;
        }
        
        card.innerHTML = `
            <div class="inspection-meta">
                <span class="meta-room">${typeIcon} ${escapeHTML(ins.classroom_name)}</span>
                <span>Por: ${escapeHTML(ins.teacher_name)} | ${ins.created_at}</span>
            </div>
            <div class="inspection-ratings-row">
                <div class="rating-item">
                    <span>Limpieza:</span>
                    <span class="rating-tag bg-${ins.cleanliness}">${ins.cleanliness}</span>
                </div>
                <div class="rating-item">
                    <span>Orden:</span>
                    <span class="rating-tag bg-${ins.order_found}">${ins.order_found}</span>
                </div>
            </div>
            ${checklistHTML}
            ${ins.comments ? `<p class="inspection-comments">"${escapeHTML(ins.comments)}"</p>` : ''}
        `;
        
        container.appendChild(card);
    });
}

// Actualizar Dashboard Estadístico
function updateStatsDashboard(stats) {
    document.getElementById('stat-rooms-value').textContent = stats.total_classrooms;
    document.getElementById('stat-labs-value').textContent = stats.labs;
    document.getElementById('stat-theories-value').textContent = stats.theories;
    document.getElementById('stat-inspections-value').textContent = stats.total_inspections;
    document.getElementById('stat-attention-value').textContent = stats.needs_attention;
    
    // Alerta visual de atención
    const alertCard = document.getElementById('attention-card');
    const alertIcon = document.getElementById('attention-icon');
    if (stats.needs_attention > 0) {
        alertIcon.classList.add('active-alert');
    } else {
        alertIcon.classList.remove('active-alert');
    }
}

// Configurar fecha actual de cabecera
function setCurrentDate() {
    const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
    const dateText = new Date().toLocaleDateString('es-ES', options);
    document.getElementById('header-date').textContent = dateText.charAt(0).toUpperCase() + dateText.slice(1);
}

// Utilidad: Escapar caracteres HTML para prevenir XSS
function escapeHTML(str) {
    if (!str) return '';
    return str
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
