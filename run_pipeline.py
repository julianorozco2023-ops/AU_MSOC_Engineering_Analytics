#Runs all .py files with one command rather than individually running every file

import subprocess
import sys

STEPS = ["load.py", "staging.py", "validate.py", "transform.py"]

for step in STEPS:
    print(f"\n=== Running {step} ===", flush=True)
    result = subprocess.run([sys.executable, step])
    if result.returncode != 0:
        sys.exit(f"\nPipeline stopped: {step} failed")
print("\nPipeline finished: data loaded, staged, validated, and transformed")