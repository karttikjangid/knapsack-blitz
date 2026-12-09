"""Time solvers the way the bounty's heat does, on a suite of test files.

usage: python3 tools/gradelike.py <python> <suite dir> <rounds> <name>=<main.py> [<name>=<main.py> ...]

Each round runs, in a random order, the empty-program control and every solver once on every test
(one process per test, as the grader runs one container per case), recording each run's CPU time
(user + sys of the child) and wall time (spawn to exit). A round's figure is the sum over the suite's
tests, like one timed run of the heat. Every output is checked against <test>.ref.

Reported per solver, over the rounds:
  cpu   net CPU ms: the round's CPU less the median control round's CPU (the heat's net)
  wall  net wall ms: the round's wall less the median control round's wall
  bar   the heat's wall-over-CPU ratio, median over rounds of (wall - g) / cpu, with g the control's
        median wall - cpu per test, summed (rules: refused above 1.15 x the field's median)
and for every pair, the mean paired difference per round with a 95% interval (t, df = rounds - 1).
Per test, the median net CPU and wall of each solver are printed too.
"""
import os
import random
import resource
import statistics
import subprocess
import sys
import tempfile
import time

T95 = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23,
       12: 2.18, 15: 2.13, 20: 2.09, 25: 2.06, 30: 2.04, 40: 2.02, 60: 2.00}


def t95(df):
    return T95.get(df) or T95[max(k for k in T95 if k <= df)] if df >= 1 else float("nan")


def run(cmd):
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)
    t1 = time.perf_counter()
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (r1.ru_utime - r0.ru_utime + r1.ru_stime - r0.ru_stime) * 1000
    return cpu, (t1 - t0) * 1000


def main():
    py, suite, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3])
    solvers = dict(a.split("=", 1) for a in sys.argv[4:])
    tests = sorted(f[:-3] for f in os.listdir(suite) if f.endswith(".in"))
    tmp = tempfile.mkdtemp()
    empty = os.path.join(tmp, "empty.py")
    open(empty, "w").close()
    names = ["control"] + list(solvers)
    # per name: per round: per test (cpu, wall)
    data = {n: [] for n in names}
    rnd = random.Random(12345)
    for _ in range(rounds):
        order = names[:]
        rnd.shuffle(order)
        for n in order:
            row = {}
            for tname in tests:
                src = os.path.join(suite, tname + ".in")
                dst = os.path.join(tmp, tname + ".out")
                if n == "control":
                    row[tname] = run([py, empty])
                else:
                    row[tname] = run([py, solvers[n], src, dst])
                    if open(dst).read().split() != open(os.path.join(suite, tname + ".ref")).read().split():
                        sys.exit(f"WRONG ANSWER: {n} on {tname}")
            data[n].append(row)
    ctl_cpu = {t: statistics.median(r[t][0] for r in data["control"]) for t in tests}
    ctl_wall = {t: statistics.median(r[t][1] for r in data["control"]) for t in tests}
    gap = sum(max(0.0, ctl_wall[t] - ctl_cpu[t]) for t in tests)
    c_cpu = sum(ctl_cpu.values())
    c_wall = sum(ctl_wall.values())
    print(f"suite {suite}: {len(tests)} tests, {rounds} rounds; control per round: cpu {c_cpu:.1f} ms, wall {c_wall:.1f} ms")
    tot = {}
    for n in solvers:
        cpu = [sum(r[t][0] for t in tests) - c_cpu for r in data[n]]
        wall = [sum(r[t][1] for t in tests) - c_wall for r in data[n]]
        bar = [(sum(r[t][1] for t in tests) - gap) / sum(r[t][0] for t in tests) for r in data[n]]
        tot[n] = (cpu, wall)
        print(f"{n:>10}: cpu {statistics.median(cpu):7.2f} ms (mean {statistics.mean(cpu):7.2f}, sd {statistics.stdev(cpu) if rounds > 1 else 0:5.2f})"
              f"  wall {statistics.median(wall):7.2f} ms (mean {statistics.mean(wall):7.2f})  bar {statistics.median(bar):.3f}")
    print("per test, median net cpu / net wall (ms):")
    print("          " + "".join(f"{n:>18}" for n in solvers))
    for t in tests:
        cells = []
        for n in solvers:
            c = statistics.median(r[t][0] for r in data[n]) - ctl_cpu[t]
            w = statistics.median(r[t][1] for r in data[n]) - ctl_wall[t]
            cells.append(f"{c:8.2f} /{w:7.2f}")
        print(f"{t:>10}" + "".join(f"{c:>18}" for c in cells))
    ns = list(solvers)
    for i in range(len(ns)):
        for j in range(i + 1, len(ns)):
            a, b = ns[i], ns[j]
            for k, label in ((0, "cpu"), (1, "wall")):
                d = [x - y for x, y in zip(tot[b][k], tot[a][k])]
                m = statistics.mean(d)
                h = t95(len(d) - 1) * statistics.stdev(d) / len(d) ** 0.5 if len(d) > 1 else float("nan")
                print(f"{b} - {a} {label}: {m:+7.2f} ms per round, 95% CI [{m - h:+7.2f}, {m + h:+7.2f}]")


main()
