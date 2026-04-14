/**
 * Advanced AI Proctoring Dashboard v2.0
 * Logic for Chart.js, Real-time APIs, and Admin actions.
 */

const UI = {
    startBtn: document.getElementById('startBtn'),
    stopBtn: document.getElementById('stopBtn'),
    statusIndicator: document.getElementById('statusIndicator'),
    statusValue: document.getElementById('statusValue'),
    suspicionFill: document.getElementById('suspicionFill'),
    suspicionVal: document.getElementById('suspicionVal'),
    explainReason: document.getElementById('explainReason'),
    explainTag: document.getElementById('explainTag'),
    logsGrid: document.getElementById('logsGrid'),
    loginHistoryBody: document.getElementById('loginHistoryBody'),
    warningOverlay: document.getElementById('warningOverlay'),
    warningText: document.getElementById('warningText'),
    toggleVideoBtn: document.getElementById('toggleVideoBtn'),
    videoCard: document.getElementById('videoCard'),
    videoStream: document.getElementById('videoStream'),
    studentName: document.getElementById('studentName'),
    secureModeBtn: document.getElementById('secureModeBtn')
};

let chart = null;
const MAX_DATA_POINTS = 30;
const API_BASE = '/api';
let authToken = localStorage.getItem('examAuthToken') || '';
let statusInterval = null;
let logsInterval = null;
let registerMode = false;
let secureMode = false;

function loadSavedAccounts() {
    try {
        return JSON.parse(localStorage.getItem('examSavedAccounts') || '[]');
    } catch {
        return [];
    }
}

function saveAccountLocally(username, password) {
    if (!username || !password) return;
    const accounts = loadSavedAccounts();
    const existing = accounts.find((item) => item.username === username);
    if (existing) {
        existing.password = password;
    } else {
        accounts.unshift({ username, password });
        if (accounts.length > 5) accounts.pop();
    }
    localStorage.setItem('examSavedAccounts', JSON.stringify(accounts));
    renderSavedAccounts();
}

function renderSavedAccounts() {
    const container = document.getElementById('savedAccounts');
    const accounts = loadSavedAccounts();
    if (!accounts.length) {
        container.innerHTML = '<strong>No saved accounts yet.</strong>';
        return;
    }
    container.innerHTML = `<strong>Saved accounts</strong>`;
    accounts.forEach((item, index) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = `${item.username} • ${'*'.repeat(Math.min(item.password.length, 8))}`;
        btn.addEventListener('click', () => {
            document.getElementById('loginUsername').value = item.username;
            document.getElementById('loginPassword').value = item.password;
        });
        container.appendChild(btn);
    });
}

function setRegisterMode(enabled) {
    registerMode = enabled;
    const title = document.getElementById('loginTitle');
    const loginBtn = document.getElementById('loginBtn');
    const toggleBtn = document.getElementById('toggleRegisterBtn');

    if (enabled) {
        title.textContent = 'Create Account';
        loginBtn.textContent = 'Register';
        toggleBtn.textContent = 'Have an account? Login';
    } else {
        title.textContent = 'Proctor Login';
        loginBtn.textContent = 'Login';
        toggleBtn.textContent = 'Create new account';
    }
}

async function doLogin() {
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value;
    if (!username || !password) {
        showLoginOverlay('Please provide a username and password.');
        return;
    }

    const endpoint = registerMode ? 'register' : 'login';
    const response = await fetch(`${API_BASE}/${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
    });
    const data = await response.json();

    if (!data.success) {
        showLoginOverlay(data.message || 'Authentication failed.');
        return;
    }

    if (registerMode) {
        showLoginOverlay('Account created. Please log in now.');
        setRegisterMode(false);
        return;
    }

    authToken = data.token;
    localStorage.setItem('examAuthToken', authToken);
    saveAccountLocally(username, password);
    hideLoginOverlay();
    startPolling();
}

function getAuthHeaders() {
    return authToken ? { Authorization: `Bearer ${authToken}` } : {};
}

function handleUnauthorized() {
    authToken = '';
    localStorage.removeItem('examAuthToken');
    showLoginOverlay('Session expired. Please log in again.');
}

async function authFetch(url, options = {}) {
    options.headers = {
        ...getAuthHeaders(),
        ...(options.headers || {})
    };

    const res = await fetch(url, options);
    if (res.status === 401) {
        handleUnauthorized();
        throw new Error('Unauthorized');
    }
    return res;
}

function startPolling() {
    if (!statusInterval) {
        statusInterval = setInterval(pollStatus, 1000);
    }
    if (!logsInterval) {
        logsInterval = setInterval(fetchLogs, 3000);
    }
    pollStatus();
    fetchLogs();
    fetchLoginHistory();
}

function showLoginOverlay(message = '') {
    document.getElementById('loginOverlay').style.display = 'flex';
    document.getElementById('loginError').textContent = message;
    renderSavedAccounts();
}

function hideLoginOverlay() {
    document.getElementById('loginOverlay').style.display = 'none';
    document.getElementById('loginError').textContent = '';
}

async function validateToken() {
    if (!authToken) {
        showLoginOverlay('Please log in to continue.');
        return false;
    }

    try {
        const res = await authFetch(`${API_BASE}/status`);
        if (res.ok) {
            hideLoginOverlay();
            startPolling();
            return true;
        }
    } catch (err) {
        console.warn('Token validation failed', err);
    }

    return false;
}

// --- Initialization ---

function initChart() {
    const ctx = document.getElementById('cheatingChart').getContext('2d');
    chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array(MAX_DATA_POINTS).fill(''),
            datasets: [{
                label: 'Suspicion Level',
                data: Array(MAX_DATA_POINTS).fill(0),
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.1)',
                fill: true,
                tension: 0.4,
                borderWidth: 3,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: { min: 0, max: 100, grid: { color: 'rgba(255,255,255,0.05)' } },
                x: { display: false }
            },
            plugins: {
                legend: { display: false }
            },
            animation: { duration: 500 }
        }
    });
}

// --- API Interactions ---

async function startSession() {
    const studentName = UI.studentName.value.trim();
    if (!studentName) {
        showWarning('Enter student name or exam ID before starting.', 4000);
        return;
    }

    try {
        const res = await authFetch(`${API_BASE}/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ student_name: studentName, secure_mode: secureMode })
        });
        const data = await res.json();
        if (data.success) {
            UI.startBtn.disabled = true;
            UI.stopBtn.disabled = false;
            showWarning("System Armed. Secure mode active.", 2000);
        } else {
            showWarning(`Camera Error: ${data.message || 'Check permissions'}`, 5000);
        }
    } catch (err) {
        console.error('Start failed:', err);
    }
}

async function stopSession() {
    try {
        const res = await authFetch(`${API_BASE}/stop`, { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            UI.startBtn.disabled = false;
            UI.stopBtn.disabled = true;
        }
    } catch (err) {
        console.error('Stop failed:', err);
    }
}

async function verifyLog(timestamp, action) {
    try {
        await authFetch(`${API_BASE}/verify`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ timestamp, action })
        });
        fetchLogs();
    } catch (err) {
        console.error('Verify action failed:', err);
    }
}

function toggleVideo() {
    const isVisible = UI.videoCard.style.display !== 'none';
    if (isVisible) {
        UI.videoCard.style.display = 'none';
        UI.videoStream.src = '';
        UI.toggleVideoBtn.textContent = 'Show Camera Feed';
    } else {
        UI.videoCard.style.display = 'block';
        // Add cache-buster to force fresh connection and pass the auth token for MJPEG feed
        UI.videoStream.src = `${API_BASE}/video_feed?token=${encodeURIComponent(authToken)}&t=${new Date().getTime()}`;
        UI.toggleVideoBtn.textContent = 'Hide Camera Feed';
    }
}

// --- Polling Logic ---

async function pollStatus() {
    try {
        const res = await authFetch(`${API_BASE}/status`);
        const data = await res.json();
        const latest = data.latest;

        // 1. Update Header Status
        UI.statusValue.textContent = data.active ? `ACTIVE · ${latest.student_name || 'Unknown'}` : 'STOPPED';
        UI.statusIndicator.className = `indicator ${data.active ? 'on' : ''}`;
        UI.startBtn.disabled = data.active;
        UI.stopBtn.disabled = !data.active;
        UI.secureModeBtn.disabled = data.active;

        // 2. Update Metrics
        const scorePct = Math.round(latest.score * 100);
        UI.suspicionFill.style.width = `${scorePct}%`;
        UI.suspicionVal.textContent = `${scorePct}%`;
        
        // Color transition for fill
        if (scorePct > 70) UI.suspicionFill.style.background = '#ef4444';
        else if (scorePct > 40) UI.suspicionFill.style.background = '#f59e0b';
        else UI.suspicionFill.style.background = '#10b981';

        // 3. Update Chart
        updateChart(scorePct);

        // 4. Update Reasoning Panel
        UI.explainReason.textContent = latest.reason;
        UI.explainTag.textContent = `STATUS: ${latest.status}`;
        UI.explainTag.className = `tag tag-${latest.status.toLowerCase()}`;

        // 5. Warning Display for Students
        if (latest.status === 'Cheating' || latest.status === 'Suspicious') {
            showWarning(latest.reason.split('(')[0]);
        } else {
            hideWarning();
        }

    } catch (e) {
        console.error("Poll Error:", e);
    }
}

function updateChart(val) {
    if (!chart) return;
    chart.data.datasets[0].data.shift();
    chart.data.datasets[0].data.push(val);
    chart.update();
}

async function fetchLogs() {
    try {
        const res = await authFetch(`${API_BASE}/logs`);
        const logs = await res.json();
        renderLogs(logs);
    } catch (err) {
        console.error('Failed to fetch logs:', err);
    }
}

async function fetchLoginHistory() {
    try {
        const res = await authFetch(`${API_BASE}/login_history`);
        const history = await res.json();
        renderLoginHistory(history);
    } catch (err) {
        console.error('Failed to fetch login history:', err);
    }
}

function renderLoginHistory(history) {
    UI.loginHistoryBody.innerHTML = '';
    if (!history || !history.length) {
        UI.loginHistoryBody.innerHTML = '<tr><td colspan="3">No login history yet.</td></tr>';
        return;
    }

    history.slice(-10).reverse().forEach(item => {
        const tr = document.createElement('tr');
        const result = item.success ? 'Success' : 'Failed';
        const color = item.success ? '#10b981' : '#ef4444';
        tr.innerHTML = `
            <td>${item.timestamp.split(' ')[1]}</td>
            <td>${item.username}</td>
            <td style="color: ${color}; font-weight: 700;">${result}</td>
        `;
        UI.loginHistoryBody.appendChild(tr);
    });
}

function renderLogs(logs) {
    UI.logsGrid.innerHTML = '';
    logs.forEach(log => {
        const tr = document.createElement('tr');
        const timestamp = log.Timestamp;
        const statusClass = `tag tag-${log.Status.toLowerCase()}`;
        
        let actions = '';
        if (log.Admin_Action === 'Pending') {
            actions = `
                <button class="admin-action-btn accept" onclick="verifyLog('${timestamp}', 'Validated')">Accept</button>
                <button class="admin-action-btn fp" onclick="verifyLog('${timestamp}', 'False Positive')">False Positive</button>
            `;
        } else {
            const color = log.Admin_Action === 'Validated' ? '#ef4444' : '#10b981';
            actions = `<span class="validated-text" style="color: ${color}">${log.Admin_Action}</span>`;
        }

        tr.innerHTML = `
            <td>${timestamp.split(' ')[1]}</td>
            <td><span class="${statusClass}">${log.Event}</span></td>
            <td>${log.Confidence}</td>
            <td>${actions}</td>
        `;
        UI.logsGrid.appendChild(tr);
    });
}

// --- Warning Helpers ---

function showWarning(text, duration = null) {
    UI.warningText.textContent = text;
    UI.warningOverlay.classList.add('show');
    if (duration) setTimeout(hideWarning, duration);
}

function hideWarning() {
    UI.warningOverlay.classList.remove('show');
}

// --- Browser Security Guards ---

function initSecurityGuards() {
    // 1. Tab Switching Detection
    document.addEventListener('visibilitychange', () => {
        if (secureMode && document.hidden) {
            showWarning("URGENT: TAB SWITCH DETECTED. Action Logged.", 5000);
            authFetch(`${API_BASE}/record_event`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    type: 'TAB_SWITCH', 
                    reason: 'User switched browser tab or minimized window' 
                })
            }).catch(err => console.warn('Tab event logging failed:', err));
        }
    });

    window.addEventListener('blur', () => {
        if (secureMode) {
            showWarning('Window lost focus. Secure mode logging active.', 4000);
            authFetch(`${API_BASE}/record_event`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    type: 'WINDOW_BLUR', 
                    reason: 'Window unfocused while secure exam mode is enabled' 
                })
            }).catch(err => console.warn('Blur event logging failed:', err));
        }
    });

    // 2. Prevent Copy/Paste/Right-Click
    const preventAction = (e) => {
        e.preventDefault();
        showWarning("Security Violation: Action Restricted.", 2000);
    };

    document.addEventListener('copy', preventAction);
    document.addEventListener('paste', preventAction);
    document.addEventListener('contextmenu', preventAction);
    
    // Prevent some keyboard shortcuts (Ctrl+C, Ctrl+V, etc.)
    document.addEventListener('keydown', (e) => {
        const forbidden = e.ctrlKey && (e.key === 'c' || e.key === 'v' || e.key === 'j' || e.key === 'u');
        if (forbidden) {
            preventAction(e);
        }

        if (secureMode && (e.key === 'F12' || (e.ctrlKey && e.shiftKey && (e.key === 'I' || e.key === 'C')))) {
            preventAction(e);
            authFetch(`${API_BASE}/record_event`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    type: 'DEVTOOLS_ATTEMPT',
                    reason: 'Attempted developer tools or restricted shortcut'
                })
            }).catch(err => console.warn('Devtools event logging failed:', err));
        }
    });
}

function toggleSecureMode() {
    secureMode = !secureMode;
    UI.secureModeBtn.textContent = secureMode ? 'Secure Mode ON' : 'Enable Secure Mode';
    UI.secureModeBtn.classList.toggle('active', secureMode);
    if (secureMode) {
        showWarning('Secure exam mode enabled.', 3000);
    } else {
        showWarning('Secure exam mode disabled.', 2000);
    }
}

// --- Init & Intervals ---

UI.startBtn.addEventListener('click', startSession);
UI.stopBtn.addEventListener('click', stopSession);
UI.toggleVideoBtn.addEventListener('click', toggleVideo);
UI.secureModeBtn.addEventListener('click', toggleSecureMode);
document.getElementById('loginBtn').addEventListener('click', doLogin);
document.getElementById('toggleRegisterBtn').addEventListener('click', () => {
    setRegisterMode(!registerMode);
    showLoginOverlay('');
});

initChart();
initSecurityGuards();
setRegisterMode(false);
renderSavedAccounts();

if (authToken) {
    validateToken();
} else {
    showLoginOverlay('Please log in to continue.');
}
