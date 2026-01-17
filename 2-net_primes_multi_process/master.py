"""
Master process for distributed prime number checking.
This script manages the task queue and result collection,
coordinating multiple worker processes over the network to process the workload.
"""
from datetime import datetime
from threading import Thread
import pickle
from multiprocessing.managers import BaseManager
from queue import Empty, Queue
from workload import is_prime, is_prime_many_times, process_item
time_start = datetime.now()

# --- Define your work items here ---
TASK_LIST = list(range(10000000, 10010000))  # 10,000 items to process
NUM_WORKERS = 3  # Tell the master how many workers to expect   
# ------------------------------------

# Set up shared queues
task_queue = Queue()
result_queue = Queue()

# Fill the task queue
print(f"Adding {len(TASK_LIST)} items to the task queue...")
for item in TASK_LIST:
    task_queue.put(item)

# Add "poison pills" (None) to the queue, one for each worker.
# This tells the workers to shut down when they see it.
for _ in range(NUM_WORKERS):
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
        result = result_queue.get(timeout=60) 
        if result is not False:
            results.append(result)

    except Empty:
        print(f"Waited 60s for a result but the queue is empty. Stopping.")
        break

print("\n--- All work complete ---")
print(f"Total results collected: {len(results)}")
print(results)
with open('results.pkl', 'wb') as f:
    pickle.dump(results, f)
print(f"Master script finished. Server thread will now shut down. time taken: {datetime.now() - time_start}")