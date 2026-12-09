"""Random cases of many shapes, each meeting one of the four bounds; writes <dir>/sNNN.in.

usage: python3 tools/stress.py <outdir> <files> [seed]
"""
import os
import random
import sys


def one(rnd):
    R = rnd.randint
    kind = rnd.choice("cvmfxb")
    if kind == "b":  # many items, small capacity (per-weight buckets)
        n = R(2001, 6000) if rnd.random() < 0.8 else 20000
        W = R(1, 255) if rnd.random() < 0.3 else R(1, 70)
        it = []
        low = R(1, W) if rnd.random() < 0.4 else 0  # a weight whose items are all nearly worthless
        for _ in range(n):
            w = R(1, W) if rnd.random() < 0.95 else R(W + 1, 10**12)
            if w == low:
                it.append((w, R(0, 10)))
                continue
            if rnd.random() < 0.5:
                v = R(0, 10**9)
            else:  # skewed: heavy weights get tiny values, so a value cut would drop them
                v = R(0, 10**9 // (w * w)) if w <= W else R(0, 10**9)
            it.append((w, v))
        if rnd.random() < 0.3:
            it += [(R(1, W), 0)] * R(1, 50)
    elif kind == "c":  # small capacity
        n = R(0, 60)
        W = R(0, 3000 // max(n, 1))
        wmax = rnd.choice([3, W // 2 + 1, W + 5, 10**12])
        vmax = rnd.choice([0, 1, 5, 100, 10**9])
        it = [(R(1, max(1, wmax)), R(0, vmax)) for _ in range(n)]
        if rnd.random() < 0.3:
            it = [(w, w + R(0, 3)) for w, _ in it]
    elif kind == "v":  # small values
        n = R(1, 60)
        vmax = R(0, 3000 // n // n + 1)
        it = [(R(1, 10**12), R(0, vmax)) for _ in range(n)]
        W = R(0, sum(w for w, _ in it))
    elif kind == "m":  # few items, anything goes
        n = R(1, 22)
        big = rnd.choice([10, 10**6, 10**12])
        it = []
        for _ in range(n):
            w = R(1, big)
            if rnd.random() < 0.5:
                v = w // max(1, big // 10**9) + R(-2, 2)
            else:
                v = R(0, 10**9)
            it.append((w, max(0, min(v, 10**9))))
        if rnd.random() < 0.2:
            it = [it[0]] * n
        W = R(0, sum(w for w, _ in it) + 2)
    elif kind == "f":  # everything usable fits
        n = R(1, 40)
        it = [(R(1, 10**12), R(0, 10**9)) for _ in range(n)]
        W = R(sum(w for w, _ in it), 10**18)
        if rnd.random() < 0.5:
            it += [(R(W + 1, max(W + 1, 10**12)), R(0, 10**9)) for _ in range(R(1, 5))] if W < 10**12 else []
    else:  # strongly correlated, capacity DP sized
        n = R(2, 80)
        W = R(1, 2000000 // n)
        it = []
        for _ in range(n):
            w = R(1, max(1, W))
            it.append((w, w + R(0, 2) * 10))
    rnd.shuffle(it)
    return [f"{len(it)} {W}"] + [f"{w} {v}" for w, v in it]


def main():
    out, files = sys.argv[1], int(sys.argv[2])
    rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 7)
    os.makedirs(out, exist_ok=True)
    for f in range(files):
        cases = [one(rnd) for _ in range(rnd.randint(1, 40))]
        lines = [str(len(cases))]
        for c in cases:
            lines += c
        with open(os.path.join(out, f"s{f:03d}.in"), "w") as fh:
            fh.write("\n".join(lines) + "\n")


main()
