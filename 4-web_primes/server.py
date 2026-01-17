import time
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from queue import Queue, Empty
from threading import Lock
import pickle
from pathlib import Path
import importlib.util
import sys

app = Flask(__name__, static_folder='static')
CORS(app)  # Enable CORS for browser requests

# Dynamic workload loading
def load_workload():
    """Dynamically load the workload module to allow for hot-reloading"""
    workload_path = Path(__file__).parent / 'workload.py'

    # Remove from sys.modules if already loaded to force reload
    if 'workload' in sys.modules:
        del sys.modules['workload']

    spec = importlib.util.spec_from_file_location("workload", workload_path)
    workload = importlib.util.module_from_spec(spec)
    sys.modules['workload'] = workload
    spec.loader.exec_module(workload)

    return workload

# Configuration
TASK_LIST = list(range(10000))  # Tasks to process
task_queue = Queue()
result_queue = Queue()
results = []
results_lock = Lock()

# Statistics
stats = {
    'total_tasks': len(TASK_LIST),
    'completed': 0,
    'results_collected': 0
}
active_workers = {}  # {worker_id: last_heartbeat_timestamp}
WORKER_TIMEOUT = 30  # Seconds before considering a worker dead
stats_lock = Lock()

# Initialize task queue
print(f"Initializing task queue with {len(TASK_LIST)} tasks...")
for item in TASK_LIST:
    task_queue.put(item)

# API Endpoints

@app.route('/')
def index():
    """Serve the main HTML page"""
    return send_from_directory('static', 'index.html')

@app.route('/workload.py')
def serve_workload():
    """Serve the Python workload file to browsers - dynamically loads the latest version"""
    # This will serve the workload.py from the same directory as server.py
    # The file will be read fresh on each request, allowing for arbitrary changes
    return send_from_directory('.', 'workload.py')

@app.route('/api/get_task', methods=['GET'])
def get_task():
    """Get a task from the queue"""
    try:
        # Try to get a task with a short timeout
        task = task_queue.get(timeout=0.1)
        return jsonify({
            'success': True,
            'task': task,
            'has_more': not task_queue.empty()
        })
    except Empty:
        return jsonify({
            'success': False,
            'message': 'No tasks available',
            'has_more': False
        })

@app.route('/api/submit_result', methods=['POST'])
def submit_result():
    """Submit a completed result"""
    data = request.json
    result = data.get('result')

    if result is not None:
        with results_lock:
            if result is not False:
                results.append(result)

        with stats_lock:
            stats['completed'] += 1
            stats['results_collected'] = len(results)

        return jsonify({
            'success': True,
            'message': 'Result received'
        })

    return jsonify({
        'success': False,
        'message': 'Invalid result'
    }), 400

@app.route('/api/worker_connect', methods=['POST'])
def worker_connect():
    """Register a new worker connection"""
    worker_id = f"worker_{time.time()}_{request.remote_addr}"
    
    with stats_lock:
        active_workers[worker_id] = time.time()

    return jsonify({
        'success': True,
        'worker_id': worker_id,
        'message': 'Connected successfully'
    })

@app.route('/api/worker_heartbeat', methods=['POST'])
def worker_heartbeat():
    """Update worker heartbeat"""
    data = request.json
    worker_id = data.get('worker_id')
    
    if worker_id:
        with stats_lock:
            active_workers[worker_id] = time.time()
            
    return jsonify({'success': True})

@app.route('/api/worker_disconnect', methods=['POST'])
def worker_disconnect():
    """Unregister a worker"""
    data = request.json
    worker_id = data.get('worker_id')
    
    if worker_id:
        with stats_lock:
            active_workers.pop(worker_id, None)

    return jsonify({
        'success': True,
        'message': 'Disconnected successfully'
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get current statistics"""
    current_time = time.time()
    
    with stats_lock:
        # Prune dead workers
        dead_workers = [wid for wid, last_seen in active_workers.items() 
                       if current_time - last_seen > WORKER_TIMEOUT]
        for wid in dead_workers:
            del active_workers[wid]
            
        current_stats = stats.copy()
        current_stats['active_workers'] = len(active_workers)

    current_stats['queue_size'] = task_queue.qsize()
    current_stats['progress_percent'] = (current_stats['completed'] / current_stats['total_tasks'] * 100) if current_stats['total_tasks'] > 0 else 0

    return jsonify(current_stats)

@app.route('/api/save_results', methods=['POST'])
def save_results():
    """Save results to file"""
    with results_lock:
        results_copy = results.copy()

    output_file = Path(__file__).parent / 'results.pkl'
    with open(output_file, 'wb') as f:
        pickle.dump(results_copy, f)

    return jsonify({
        'success': True,
        'message': f'Saved {len(results_copy)} results to {output_file}',
        'count': len(results_copy)
    })

if __name__ == '__main__':
    print("="*50)
    print("Starting Distributed Computing Server")
    print("="*50)
    print(f"Total tasks: {len(TASK_LIST)}")
    print(f"Server will be available at: http://0.0.0.0:5554")
    print(f"Access from other machines using this computer's IP address")
    print("="*50)

    # Run the Flask server
    # Use 0.0.0.0 to make it accessible on the network
    app.run(host='0.0.0.0', port=5554, debug=True, threaded=True)
