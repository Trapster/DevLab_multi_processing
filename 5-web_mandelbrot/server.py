import time
from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
from queue import Queue, Empty
from threading import Lock
import pickle
from pathlib import Path
import importlib.util
import sys
from PIL import Image
import io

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
WIDTH = 10000
HEIGHT = 10000
MAX_ITER = 100
TASK_LIST = [y for y in range(HEIGHT)] # Process by ROW
task_queue = Queue()
# Results dict to easily map row -> data. Key: y, Value: row_data
results = {} 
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
print(f"Initializing task queue with {len(TASK_LIST)} rows...")
for y in TASK_LIST:
    # Task is: (y, width, height, max_iter)
    task_queue.put((y, WIDTH, HEIGHT, MAX_ITER))

# API Endpoints

@app.route('/')
def index():
    """Serve the main HTML page"""
    return send_from_directory('static', 'index.html')

@app.route('/workload.py')
def serve_workload():
    """Serve the Python workload file to browsers - dynamically loads the latest version"""
    # This will serve the workload.py from the same directory as server.py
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
        # Result is (y, row_data)
        y, row_data = result
        
        with results_lock:
            if y not in results: # Avoid duplicates if re-processed
                results[y] = row_data
                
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

@app.route('/api/preview_image')
def preview_image():
    """Generate and return a preview of the current Mandelbrot set"""
    with results_lock:
        # Create a new image
        img = Image.new('RGB', (WIDTH, HEIGHT), "black")
        pixels = img.load()
        
        # Fill in known rows
        for y, row_data in results.items():
            if 0 <= y < HEIGHT:
                for x, iteration in enumerate(row_data):
                    if x < WIDTH:
                        if iteration == MAX_ITER:
                            color = (0, 0, 0)
                        else:
                            hue = int(255 * iteration / MAX_ITER)
                            color = (hue, 255 - hue, (hue * 2) % 255)
                        pixels[x, y] = color
    
    # Save to buffer
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

@app.route('/api/download/<filename>')
def download_file(filename):
    """Download a file from the server directory"""
    return send_from_directory('.', filename, as_attachment=True)

@app.route('/api/save_results', methods=['POST'])
def save_results():
    """Save results to file and generate final image"""
    with results_lock:
        results_copy = results.copy()

    # Save raw data
    output_file_pkl = Path(__file__).parent / 'results.pkl'
    with open(output_file_pkl, 'wb') as f:
        pickle.dump(results_copy, f)

    # Generate and save final image
    img = Image.new('RGB', (WIDTH, HEIGHT), "black")
    pixels = img.load()
    
    for y, row_data in results_copy.items():
         if 0 <= y < HEIGHT:
            for x, iteration in enumerate(row_data):
                if x < WIDTH:
                    if iteration == MAX_ITER:
                        color = (0, 0, 0)
                    else:
                        hue = int(255 * iteration / MAX_ITER)
                        color = (hue, 255 - hue, (hue * 2) % 255)
                    pixels[x, y] = color

    filename_png = f'mandelbrot_{int(time.time())}.png'
    output_file_png = Path(__file__).parent / filename_png
    img.save(output_file_png)

    return jsonify({
        'success': True,
        'message': f'Saved results to {output_file_pkl} and image to {output_file_png}',
        'count': len(results_copy),
        'filename': filename_png,
        'download_url': f'/api/download/{filename_png}'
    })

if __name__ == '__main__':
    print("="*50)
    print("Starting Distributed Mandelbrot Server")
    print("="*50)
    print(f"Total tasks: {len(TASK_LIST)}")
    print(f"Server will be available at: http://0.0.0.0:5555")
    print(f"Access from other machines using this computer's IP address")
    print("="*50)

    # Run the Flask server
    app.run(host='0.0.0.0', port=5555, debug=True, threaded=True)
