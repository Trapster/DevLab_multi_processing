// Worker Manager (Runs on Main Thread)
// Manages multiple Web Workers running Pyodide

// State
let workers = [];
let isRunning = false;
let tasksCompleted = 0;
let aggregatedStats = {
    activeWorkers: 0,
    totalCompleted: 0
};

// UI Elements
const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const statusDot = document.getElementById('statusDot');
const statusText = document.getElementById('statusText');
const logOutput = document.getElementById('logOutput');
const coreCountSelect = document.getElementById('coreCount');

// Statistics elements
const tasksCompletedEl = document.getElementById('tasksCompleted');
const totalCompletedEl = document.getElementById('totalCompleted');
const activeWorkersEl = document.getElementById('activeWorkers');
const progressPercentEl = document.getElementById('progressPercent');
const progressBar = document.getElementById('progressBar');

// Initialize Core Selector
function initCoreSelector() {
    const maxCores = navigator.hardwareConcurrency || 4;
    coreCountSelect.innerHTML = '';

    // Add options
    for (let i = 1; i <= maxCores; i++) {
        const option = document.createElement('option');
        option.value = i;
        option.textContent = `${i} Core${i > 1 ? 's' : ''}`;
        if (i === maxCores) option.selected = true; // Default to max
        coreCountSelect.appendChild(option);
    }
}

// Event Listeners
startBtn.addEventListener('click', startWorkers);
stopBtn.addEventListener('click', stopWorkers);

// Logging function
function log(message, type = 'info') {
    const timestamp = new Date().toLocaleTimeString();
    const logEntry = document.createElement('div');
    logEntry.className = `log-entry log-${type}`;
    logEntry.textContent = `[${timestamp}] ${message}`;
    logOutput.appendChild(logEntry);
    logOutput.scrollTop = logOutput.scrollHeight;
}

// Update status indicator
function updateStatus(status, text) {
    statusDot.className = `status-dot status-${status}`;
    statusText.textContent = text;
}

// Update statistics from server
async function updateServerStats() {
    try {
        const response = await fetch('/api/stats');
        const stats = await response.json();

        totalCompletedEl.textContent = stats.completed.toLocaleString();
        activeWorkersEl.textContent = stats.active_workers; // Server side view of workers
        progressPercentEl.textContent = stats.progress_percent.toFixed(1) + '%';
        progressBar.style.width = stats.progress_percent + '%';
    } catch (error) {
        console.error('Error updating stats:', error);
    }
}

// Handle messages from workers
function handleWorkerMessage(e) {
    const { type, data } = e.data;

    switch (type) {
        case 'log':
            log(data.message, data.type);
            break;

        case 'connected':
            // Worker connected
            break;

        case 'task_completed':
            tasksCompleted++;
            tasksCompletedEl.textContent = tasksCompleted;
            // data.task is [y, width, height, max_iter]
            // We just want to log "Row Y completed"
            const row = Array.isArray(data.task) ? data.task[0] : data.task;
            log(`Row ${row} completed`, 'success');
            break;

        case 'status':
            // Build a status string or just ignore individual updates to avoid noise
            break;

        case 'stopped':
            // Worker stopped
            break;
    }
}

// Start Workers
async function startWorkers() {
    if (isRunning) return;

    const numWorkers = parseInt(coreCountSelect.value);

    startBtn.disabled = true;
    stopBtn.disabled = false;
    coreCountSelect.disabled = true;
    isRunning = true;
    tasksCompleted = 0;
    workers = [];

    log(`Starting ${numWorkers} worker threads...`, 'info');
    updateStatus('working', `Initializing ${numWorkers} workers...`);

    for (let i = 0; i < numWorkers; i++) {
        try {
            const worker = new Worker('/static/pyodide_worker.js');
            worker.onmessage = handleWorkerMessage;
            worker.postMessage({ type: 'start' });
            workers.push(worker);
        } catch (error) {
            log(`Failed to create worker ${i + 1}: ${error.message}`, 'error');
        }
    }

    // Start stats update interval
    const statsInterval = setInterval(() => {
        if (!isRunning) clearInterval(statsInterval);
        else updateServerStats();
    }, 2000);
}

// Stop Workers
async function stopWorkers() {
    if (!isRunning) return;

    log('Stopping all workers...', 'info');

    workers.forEach(worker => {
        worker.postMessage({ type: 'stop' });
        // Give it a moment to cleanup then terminate
        setTimeout(() => worker.terminate(), 1000);
    });

    workers = [];
    isRunning = false;

    startBtn.disabled = false;
    stopBtn.disabled = true;
    coreCountSelect.disabled = false;
    updateStatus('idle', 'Idle');

    log('All workers stopped.', 'info');
}

// Handle page unload
window.addEventListener('beforeunload', () => {
    stopWorkers();
});

// Initialization
initCoreSelector();
updateServerStats();
setInterval(updateServerStats, 5000);

log('Ready. Select cores and click Start to begin.', 'info');
