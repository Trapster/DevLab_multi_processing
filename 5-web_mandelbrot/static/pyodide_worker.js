// Pyodide Worker Script (Runs in a separate thread)
importScripts("https://cdn.jsdelivr.net/pyodide/v0.24.1/full/pyodide.js");

let pyodide = null;
let isRunning = false;
let tasksCompleted = 0;
let workerId = null;

// Communicates back to main thread
function postMsg(type, data) {
    self.postMessage({ type, data });
}

function log(message, type = 'info') {
    postMsg('log', { message, type });
}

async function initPyodide() {
    if (pyodide) return pyodide;

    try {
        pyodide = await loadPyodide({
            indexURL: "https://cdn.jsdelivr.net/pyodide/v0.24.1/full/"
        });

        // Fetch and load the workload.py file
        const workloadResponse = await fetch('/workload.py');
        const workloadCode = await workloadResponse.text();

        // Run the workload code in Pyodide
        await pyodide.runPythonAsync(workloadCode);
        return pyodide;
    } catch (error) {
        log(`Error initializing Pyodide: ${error.message}`, 'error');
        throw error;
    }
}

// Heartbeat
let heartbeatInterval = null;

async function sendHeartbeat() {
    if (!workerId) return;
    try {
        await fetch('/api/worker_heartbeat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ worker_id: workerId })
        });
    } catch (error) {
        // Silent fail on heartbeat
    }
}

async function registerWorker() {
    try {
        const response = await fetch('/api/worker_connect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await response.json();
        workerId = data.worker_id;
        postMsg('connected', { workerId });

        // Start heartbeat
        heartbeatInterval = setInterval(sendHeartbeat, 10000);
    } catch (error) {
        log(`Error connecting to server: ${error.message}`, 'error');
        throw error;
    }
}

async function unregisterWorker() {
    if (heartbeatInterval) {
        clearInterval(heartbeatInterval);
        heartbeatInterval = null;
    }

    if (!workerId) return;

    try {
        await fetch('/api/worker_disconnect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ worker_id: workerId })
        });
        workerId = null;
    } catch (error) {
        // Silent fail on disconnect
    }
}

async function processTask(task) {
    try {
        // task is just a row index (integer) now? No, wait. 
        // In server.py: task_queue.put((y, WIDTH, HEIGHT, MAX_ITER))
        // So task is a tuple (or list in JS) [y, width, height, max_iter]

        // We need to pass this list to the python function. 
        // Pyodide handles type conversion automatically for basic types.

        // Let's assume 'workload' module is loaded and 'process_item' is available.
        // We need to make sure we access it correctly.
        // The previous code used: `await pyodide.runPythonAsync(workloadCode);` which runs at top level.
        // So `process_item` should be in globals.

        // Convert JS array to Python tuple/list if needed, but Pyodide might handle it.
        // task is [y, width, height, max_iter]

        // Use globals.get('process_item') might be safer.
        const process_item = pyodide.globals.get('process_item');
        const result = process_item(task);

        // Result is a Python object (tuple), we need to convert it to JS
        // toJS() works for Pyodide proxies.
        const resultJS = result.toJs();

        // Clean up python object handle
        result.destroy();

        return resultJS;
    } catch (error) {
        log(`Error processing task ${task}: ${error.message}`, 'error');
        return null;
    }
}

async function workLoop() {
    while (isRunning) {
        try {
            const taskResponse = await fetch('/api/get_task');
            const taskData = await taskResponse.json();

            if (!taskData.success || !taskData.has_more) {
                log('No more tasks available', 'info');
                // Don't stop the worker fully, just pause/wait? 
                // Original logic stopped the worker. Let's send a 'finished' msg.
                postMsg('finished');
                isRunning = false;
                break;
            }

            const task = taskData.task;
            postMsg('status', `Processing task: ${task}`);

            const result = await processTask(task);

            if (result !== null) {
                const submitResponse = await fetch('/api/submit_result', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ result: result })
                });

                const submitData = await submitResponse.json();
                if (submitData.success) {
                    tasksCompleted++;
                    postMsg('task_completed', { task, result, count: tasksCompleted });
                }
            }

        } catch (error) {
            log(`Error in work loop: ${error.message}`, 'error');
            await new Promise(resolve => setTimeout(resolve, 1000));
        }
    }
}

// Handle messages from main thread
self.onmessage = async function (e) {
    const { type, data } = e.data;

    if (type === 'start') {
        if (isRunning) return;
        isRunning = true;
        try {
            await initPyodide();
            await registerWorker();
            await workLoop();
        } catch (err) {
            log(`Worker crashed: ${err.message}`, 'error');
            isRunning = false;
        }
    } else if (type === 'stop') {
        isRunning = false;
        await unregisterWorker();
        postMsg('stopped');
    }
};
