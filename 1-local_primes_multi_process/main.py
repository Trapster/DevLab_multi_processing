"""
Local multi-processing implementation of prime number checking.
This script uses a pool of worker processes to check primality in parallel,
demonstating the performance benefits of multiprocessing for CPU-bound tasks.
"""
from datetime import datetime
from tqdm import tqdm
import pickle
import multiprocessing
import functools

def is_prime_many_times(n, times):
    is_prime_checks = []
    for i in range(times):
        if n <= 1:
            is_prime_checks.append(False)
        for j in range(2, int(n**0.5) + 1):
            if n % j == 0:
                is_prime_checks.append(False)
        is_prime_checks.append(n)
    return is_prime_checks[0]

def main():
    time_start = datetime.now()
    
    # Same range as master.py
    TASK_LIST = list(range(10000000, 10010000))
    NUM_Local_WORKERS = max(1, multiprocessing.cpu_count() - 1)
    
    print(f"Processing {len(TASK_LIST)} items locally with {NUM_Local_WORKERS} processes...")
    
    results = []
    
    worker_func = functools.partial(is_prime_many_times, times=100)
    
    with multiprocessing.Pool(processes=NUM_Local_WORKERS) as pool:
        for result in tqdm(pool.imap(worker_func, TASK_LIST), total=len(TASK_LIST)):
            if result is not False:
                results.append(result)
            
    print("\n--- All work complete ---")
    print(f"Total results collected: {len(results)}")
    print(results)
    
    with open('results.pkl', 'wb') as f:
        pickle.dump(results, f)
        
    print(f"Script finished. time taken: {datetime.now() - time_start}")

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
