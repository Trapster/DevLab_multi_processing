"""
Workload definition for Mandelbrot Set generation.
Contains the function to calculate a single row of the Mandelbrot set.
"""

def calculate_mandelbrot_row(y, width, height, max_iterations):
    """
    Calculates a single row of the Mandelbrot set.
    Returns a list of iteration counts for that row.
    """
    row_data = []
    
    # Define the complex plane area we want to view
    # You can pan/zoom by changing these values
    x_min, x_max = -2.0, 1.0
    y_min, y_max = -1.5, 1.5
    
    # Calculate scale factors to map pixel coordinates to complex plane
    x_scale = (x_max - x_min) / width
    y_scale = (y_max - y_min) / height
    
    # imaginary part for this row
    cy = y_min + y * y_scale
    
    for x in range(width):
        cx = x_min + x * x_scale
        c = complex(cx, cy)
        z = 0j
        
        iteration = 0
        while abs(z) <= 2 and iteration < max_iterations:
            z = z*z + c
            iteration += 1
            
        row_data.append(iteration)
        

    return row_data

def process_item(item):
    """The actual work to be done. This will be run on the worker."""
    # item is now a tuple: (y, width, height, max_iterations)
    y, width, height, max_iter = item
    
    row_data = calculate_mandelbrot_row(y, width, height, max_iter)
    
    # Return the row index so the master knows which row this is
    return (y, row_data)
