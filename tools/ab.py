"""A/B timing: alternate two solvers run by run on each test, keep each one's best CPU ms.

usage: python3 tools/ab.py <python> <a.py> <b.py> <dir with tNN.in> [rounds]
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
    py, a, b, d = sys.argv[1:5]
    rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 15
    out = os.path.join(tempfile.mkdtemp(), "o.out")
    ta = tb = 0.0
    for f in sorted(x for x in os.listdir(d) if x.endswith(".in")):
        src = os.path.join(d, f)
        ba = bb = 1e9
        for _ in range(rounds):
            ba = min(ba, cpu_of([py, a, src, out]))
            bb = min(bb, cpu_of([py, b, src, out]))
        ta += ba
        tb += bb
        print(f"{f[:-3]:>10}  a {ba:7.2f}  b {bb:7.2f}  b-a {bb - ba:+6.2f}")
    print(f"{'total':>10}  a {ta:7.2f}  b {tb:7.2f}  b-a {tb - ta:+6.2f}")


main()
