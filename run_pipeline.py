import subprocess
import sys

STEPS = ["load.py", "staging.py", "validate.py", "transform.py"]

for step in STEPS:
#flush=True prints the header right away. Without it, the output from the steps can appear before their headers
    print(f"\n=== Running {step} ===", flush=True)
#subprocess.run(...) runs another Python file as if you'd click Run on it, and waits for it to finish
#sys.executable is the Python from you .venv so each step has DuckDB installed
    result = subprocess.run([sys.executable, step])
#returncode is 0 when a script finishes normally, and non-zero when it crashes or raises an error
    if result.returncode != 0:
        sys.exit(f"\nPipeline stopped: {step} failed")
#sys.exit(...) stops the pipeline and print why. Without it, a failed validation would still say 'finished'

print("\nPipeline finished: data loaded, staged, validated, and transformed")