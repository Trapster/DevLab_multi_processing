"""
Single-process implementation of prime number checking.
This script demonstrates a basic, blocking approach to finding primes in a range,
serving as a baseline for performance comparison with multi-processing versions.
"""
from datetime import datetime
from tqdm import tqdm
import pickle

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
    print(f"Processing {len(TASK_LIST)} items locally...")
    
    results = []
    
    for item in tqdm(TASK_LIST):
        # Using the same workload call as worker.py/workload.py logic (100 times)
        result = is_prime_many_times(item, 100)
        if result is not False:
            results.append(result)
            
    print("\n--- All work complete ---")
    print(f"Total results collected: {len(results)}")
    print(results)
    
    with open('results.pkl', 'wb') as f:
        pickle.dump(results, f)
        
    print(f"Script finished. time taken: {datetime.now() - time_start}")

if __name__ == "__main__":
    main()
