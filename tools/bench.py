"""Check a solver against .ref answers and time it, net of an empty program.

usage: python3 tools/bench.py <python> <main.py> <dir with tNN.in and tNN.ref> [repeats]
Prints per test the best CPU ms (user + sys of the child, minus the empty program's best).
"""
import os
import resource
import subprocess
import sys
import tempfile


def cpu_of(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(cmd, check=True)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime) * 1000


def main():
    py, prog, d = sys.argv[1], sys.argv[2], sys.argv[3]
    reps = int(sys.argv[4]) if len(sys.argv) > 4 else 5
    tmp = tempfile.mkdtemp()
    empty = os.path.join(tmp, "empty.py")
    open(empty, "w").close()
    null = min(cpu_of([py, empty]) for _ in range(reps))
    total = 0.0
    bad = 0
    for f in sorted(os.listdir(d)):
        if not f.endswith(".in"):
            continue
        src = os.path.join(d, f)
        dst = os.path.join(tmp, f[:-3] + ".out")
        best = min(cpu_of([py, prog, src, dst]) for _ in range(reps)) - null
        ok = open(dst).read().split() == open(src[:-3] + ".ref").read().split()
        bad += not ok
        total += best
        print(f"{f[:-3]:>12} {best:8.2f} ms {'ok' if ok else 'WRONG'}")
    print(f"{'total':>12} {total:8.2f} ms  null {null:.2f} ms  wrong {bad}")


main()
