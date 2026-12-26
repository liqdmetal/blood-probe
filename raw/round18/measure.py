"""Run both binaries on one CPU, alternating launch order."""
import statistics
import subprocess
import sys
import time

before, after, mode = sys.argv[1:]
samples = {before: [], after: []}
for program in samples:
    subprocess.run([program, mode], check=True)
for i in range(7):
    for program in ((before, after) if i % 2 == 0 else (after, before)):
        start = time.perf_counter()
        subprocess.run([program, mode], check=True)
        samples[program].append(time.perf_counter() - start)
for name, runs in samples.items():
    print(name, [round(t, 4) for t in runs], "median", statistics.median(runs))
print("speedup", statistics.median(samples[before]) / statistics.median(samples[after]))
