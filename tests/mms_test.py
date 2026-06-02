import subprocess
import os

def capture_wayland_area():
    """
    Uses slurp to select an area and grim to capture it.
    Requires 'grim' and 'slurp' installed on the system.
    """
    # 1. Use slurp to get the geometry of the selected area
    # This will turn the cursor into a crosshair for the user to draw a box
    result = subprocess.run(['slurp'], capture_output=True, text=True)
    
    if result.returncode != 0:
        print("Selection cancelled or failed.")
        return None
    
    geometry = result.stdout.strip() # Example: "100,100 400x300"
    
    # 2. Use grim to capture the specific geometry
    output_file = "capture.png"
    subprocess.run(['grim', '-g', geometry, output_file])
    
    print(f"Captured area {geometry} to {output_file}")
    return output_file

# Call this when the user clicks your "Capture" button
# capture_wayland_area()