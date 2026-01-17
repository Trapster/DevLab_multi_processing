"""
Workload definition for prime number checking.
Contains the functions to be executed by worker processes.
"""

def is_prime(n):
    if n <= 1:
        return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return n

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

def process_item(item):
    """The actual work to be done. This will be run on the worker."""
    print(f"  Processing item: {item}")
    result = is_prime_many_times(item, 100) 
    print(f"  Finished item: {item}")
    return result
