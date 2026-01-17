"""
Worker process for distributed Mandelbrot Set generation.
Connects to the master to receive row rendering tasks and returns the computed pixel data.
"""
import argparse
import time
import multiprocessing
from multiprocessing.managers import BaseManager
from queue import Empty
from workload import calculate_mandelbrot_row, process_item


# Set up the manager class
class QueueManager(BaseManager):
    pass

# Register the queue methods (must match the master)
QueueManager.register('get_task_queue')
QueueManager.register('get_result_queue')

# Connect to the master
# ========================================================================
# CONFIGURATION: Replace '<YOUR_MASTER_IP>' with your Master PC's IP address
# - Use 'localhost' for local testing (with -l flag)
# - Use your VPN/network IP for distributed computing across machines
# ========================================================================
master_ip_local = 'localhost' 
master_ip_vpn = '<YOUR_MASTER_IP>'  # <-- CHANGE THIS to your master's IP
port = 50000
authkey = b'your_secret_password'  # Must be the same as the master


# for each core in the machine -1 (to leave one free for the OS)
NUM_Local_WORKERS = max(1, multiprocessing.cpu_count() - 1)


def worker_main(master_ip):
    print(f"Connecting to master at {master_ip}:{port}...")
    time.sleep(2)  # Just a small delay for clarity in output
    manager = QueueManager(address=(master_ip, port), authkey=authkey)
    manager.connect()

    print("Connected! Getting queues...")
    task_queue = manager.get_task_queue()
    result_queue = manager.get_result_queue()

    print("Worker ready. Waiting for tasks...")

    tasks_processed = 0
    # Start the work loop
    while True:
        try:
            # Get a task from the queue
            item = task_queue.get()

            # Check for the "poison pill" (None)
            if item is None:
                # Put the pill back for other workers!
                task_queue.put(None)
                print("No more tasks. Worker shutting down.")
                break
            
            # --- Run the actual processing function ---
            result = process_item(item)
            # ------------------------------------------

            # Put the result back in the result queue
            result_queue.put(result)
            
            tasks_processed += 1
            if tasks_processed % 50 == 0:
                 print(f"Processed {tasks_processed} tasks...", flush=True)

        except (EOFError, ConnectionResetError):
            print("Connection to master lost. Exiting.")
            break
        except Exception as e:
            print(f"An error occurred: {e}")
            break

    print("Worker finished.")

if __name__ == '__main__':
    # Add args to support local vs vpn ip selection
    parser = argparse.ArgumentParser()
    parser.add_argument('-l', '--local', action='store_true', help='Connect to local master instead of VPN')
    args = parser.parse_args()

    master_ip = master_ip_local if args.local else master_ip_vpn

    print(f"Spawning {NUM_Local_WORKERS} worker processes...")
    
    processes = []
    for _ in range(NUM_Local_WORKERS):
        p = multiprocessing.Process(target=worker_main, args=(master_ip,))
        p.start()
        processes.append(p)
        
    for p in processes:
        p.join()