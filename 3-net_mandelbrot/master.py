"""
Master process for distributed Mandelbrot Set generation.
Manages the task queue (rows to render), collects results, and assembles the final image.
"""
from datetime import datetime
from threading import Thread
from multiprocessing.managers import BaseManager
from queue import Empty, Queue
from PIL import Image
from workload import process_item

# Image Settings
WIDTH = 10000
HEIGHT = 10000
MAX_ITER = 100

time_start = datetime.now()

# --- Define work items ---
# We process by ROW.
TASK_LIST = [y for y in range(HEIGHT)]

# Set up shared queues
task_queue = Queue()
result_queue = Queue()

# Fill the task queue
print(f"Adding {len(TASK_LIST)} rows to the task queue...")
for y in TASK_LIST:
    # Task is: (y, width, height, max_iter)
    task_queue.put((y, WIDTH, HEIGHT, MAX_ITER))

# Add "poison pills" (None) to the queue, one for each worker.
# This tells the workers to shut down when they see it.
task_queue.put(None)

# Set up the manager
class QueueManager(BaseManager):
    pass

# Register the queues with the manager
QueueManager.register('get_task_queue', callable=lambda: task_queue)
QueueManager.register('get_result_queue', callable=lambda: result_queue)

# Start the manager server
# Use '0.0.0.0' to make it accessible on your VPN (any network interface)
# Use a simple 'authkey' like a password to secure it
port = 50000
authkey = b'your_secret_password'
manager = QueueManager(address=('0.0.0.0', port), authkey=authkey)

print(f"Master server starting on port {port}...")
server = manager.get_server()

# Start the server in a thread so we can collect results in the main thread
server_thread = Thread(target=server.serve_forever)
server_thread.daemon = True
server_thread.start()

print("Collecting results...")
results = []
expected_results = len(TASK_LIST) 

for i in range(expected_results):
    try:
        # Wait for a result to come in
        # Added a long timeout to prevent hanging forever if a worker dies
        result = result_queue.get(timeout=60) 
        if result is not False:
            results.append(result)
            if i % 50 == 0:
                print(f"Progress: {len(results)}/{expected_results} rows received")

    except Empty:
        print(f"Waited 60s for a result but the queue is empty. Stopping.")
        break

print("\n--- All work complete ---")
print(f"Total results collected: {len(results)}")

# Sort results by row index (y)
results.sort(key=lambda x: x[0])

print("Generating image...")
img = Image.new('RGB', (WIDTH, HEIGHT), "black")
pixels = img.load()

for y, row_data in results:
    for x, iteration in enumerate(row_data):
        # Determine color based on iteration count
        if iteration == MAX_ITER:
            color = (0, 0, 0) # In the set -> Black
        else:
            # Simple coloring: Map iteration count to a color gradient
            # This is a basic modulo trick, you can get fancy here
            hue = int(255 * iteration / MAX_ITER)
            color = (hue, 255 - hue, (hue * 2) % 255)
            
        pixels[x, y] = color

# Save the image
filename = f'mandelbrot_distributed_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
img.save(filename)
print(f"Image saved to {filename}")

print(f"Master script finished. Server thread will now shut down. time taken: {datetime.now() - time_start}")
