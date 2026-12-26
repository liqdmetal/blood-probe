"""Run both binaries on one CPU, alternating launch order."""
import statistics
import subprocess
import sys
import resource


def child_cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


before, after, mode = sys.argv[1:]
samples = {before: [], after: []}
for program in samples:
    subprocess.run([program, mode], check=True)
for i in range(15):
    for program in ((before, after) if i % 2 == 0 else (after, before)):
        start = child_cpu()
        subprocess.run([program, mode], check=True)
        samples[program].append(child_cpu() - start)
for name, runs in samples.items():
    print(name, [round(t, 4) for t in runs], "median", statistics.median(runs))
print("speedup", statistics.median(samples[before]) / statistics.median(samples[after]))
