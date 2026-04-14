/*
   AI Exam Proctor — Frontend Logic
   Handles API communication, polling, and DOM updates.
*/

const UI = {
    startBtn: document.getElementById('startBtn'),
    stopBtn: document.getElementById('stopBtn'),
    statusDot: document.getElementById('statusDot'),
    statusText: document.getElementById('statusText'),
    alertMsg: document.getElementById('alertMsg'),
    alertBox: document.getElementById('latestAlert'),
    logsBody: document.getElementById('logsBody'),
    suspiciousCount: document.getElementById('suspiciousCount'),
    cheatingCount: document.getElementById('cheatingCount')
};

const API_BASE = '/api';
let pollInterval = null;

// --- API Calls ---

async function startMonitoring() {
    try {
        const response = await fetch(`${API_BASE}/start`, { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            updateUI(true);
            showTemporaryAlert('System starting...', 'normal');
        } else {
            alert(data.message);
        }
    } catch (err) {
        console.error('Failed to start:', err);
    }
}

async function stopMonitoring() {
    try {
        const response = await fetch(`${API_BASE}/stop`, { method: 'POST' });
        const data = await response.json();
        if (data.success) {
            updateUI(false);
            showTemporaryAlert('System stopped.', 'normal');
        }
    } catch (err) {
        console.error('Failed to stop:', err);
    }
}

async function fetchStatus() {
    try {
        const response = await fetch(`${API_BASE}/status`);
        const data = await response.json();
        
        // Update live status indicator
        UI.statusDot.className = `status-dot ${data.is_active ? 'active' : ''}`;
        UI.statusText.textContent = `System ${data.status}`;
        
        // Update alert display
        updateAlertDisplay(data.latest_alert);
        
        // Update buttons if needed
        UI.startBtn.disabled = data.is_active;
        UI.stopBtn.disabled = !data.is_active;
    } catch (err) {
        console.error('Failed to fetch status:', err);
    }
}

async function fetchLogs() {
    try {
        const response = await fetch(`${API_BASE}/logs?limit=15`);
        const logs = await response.json();
        renderLogs(logs);
        updateStats(logs);
    } catch (err) {
        console.error('Failed to fetch logs:', err);
    }
}

// --- UI Helpers ---

function updateUI(isActive) {
    UI.startBtn.disabled = isActive;
    UI.stopBtn.disabled = !isActive;
}

function updateAlertDisplay(message) {
    UI.alertMsg.textContent = message;
    
    // Determine category and style
    UI.alertBox.className = 'alert-box';
    if (message.includes('Cheating')) {
        UI.alertBox.classList.add('cheating');
    } else if (message.includes('Suspicious')) {
        UI.alertBox.classList.add('suspicious');
    } else if (message.includes('Normal')) {
        UI.alertBox.classList.add('normal');
    }
}

function showTemporaryAlert(msg, type) {
    UI.alertMsg.textContent = msg;
    UI.alertBox.className = `alert-box ${type}`;
}

function renderLogs(logs) {
    UI.logsBody.innerHTML = '';
    logs.forEach(log => {
        const tr = document.createElement('tr');
        const statusClass = `tag tag-${log.Status.toLowerCase()}`;
        
        tr.innerHTML = `
            <td>${log.Timestamp}</td>
            <td><span class="${statusClass}">${log.Status}</span></td>
            <td>${log.Message}</td>
        `;
        UI.logsBody.appendChild(tr);
    });
}

function updateStats(logs) {
    let suspicious = 0;
    let cheating = 0;
    
    // In a real app, this would come from a backend stats endpoint
    // Here we just count from the available logs for demonstration
    logs.forEach(log => {
        if (log.Status === 'Suspicious') suspicious++;
        if (log.Status === 'Cheating') cheating++;
    });
    
    UI.suspiciousCount.textContent = suspicious;
    UI.cheatingCount.textContent = cheating;
}

// --- Init ---

UI.startBtn.addEventListener('click', startMonitoring);
UI.stopBtn.addEventListener('click', stopMonitoring);

// Start polling
fetchStatus();
fetchLogs();
setInterval(() => {
    fetchStatus();
    fetchLogs();
}, 2000);
