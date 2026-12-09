"""Write test files shaped like the bounty's ten hidden tests (from the rules' descriptions).

usage: python3 tools/gen.py <outdir> [seed]
"""
import os
import random
import sys


def case(items, W):
    return [f"{len(items)} {W}"] + [f"{w} {v}" for w, v in items]


def write(path, cases):
    lines = [str(len(cases))]
    for c in cases:
        lines += c
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    out = sys.argv[1]
    rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    R = rnd.randint
    os.makedirs(out, exist_ok=True)
    T = {}
    # edge cases
    e = []
    e.append(case([], 0))
    e.append(case([], 5))
    e.append(case([(3, 4), (5, 6)], 0))
    e.append(case([(9, 4), (15, 6)], 8))
    e.append(case([(7, 9)], 7))
    e.append(case([(1, 0), (2, 0), (3, 0)], 4))
    e.append(case([(3, 5)] * 4, 7))
    e.append(case([(1, 2), (5, 9), (5, 9)], 10))
    e.append(case([(6, 10)], 12))
    e.append(case([(10**12, 10**9)] * 5, 10**18))
    e.append(case([(10**12, 10**9), (10**12, 10**9 - 1)], 10**12))
    e.append(case([(R(10**8, 10**12), R(0, 10)) for _ in range(20)], 3 * 10**12))
    e.append(case([(R(10**11, 10**12), R(10**8, 10**9)) for _ in range(18)], 4 * 10**12))
    e.append(case([(R(1, 30), R(0, 100)) for _ in range(10)], 50))
    e.append(case([(5, 5), (4, 4), (3, 3)], 7))
    e.append(case([(10**12, 1)], 10**12 - 1))
    T["t01"] = e
    # 1500 small random
    T["t02"] = [case([(R(1, 40), R(0, 100)) for _ in range(R(1, 12))], R(0, 60)) for _ in range(1500)]
    # 3 x 15000 all fit
    c = []
    it = [(R(1, 10**12), R(0, 10**9)) for _ in range(15000)]
    c.append(case(it, sum(w for w, _ in it)))
    it = [(R(1, 10**12), R(0, 10**9)) for _ in range(15000)]
    c.append(case(it, 10**18))
    W = 9 * 10**11
    it = [(R(1, 9 * 10**7), R(0, 10**9)) for _ in range(10000)] +[(R(W + 1, 10**12), R(0, 10**9)) for _ in range(5000)]
    rnd.shuffle(it)
    c.append(case(it, W))
    T["t03"] = c
    # N 20000, W 4000, 250 usable
    it = [(R(1, 4000), R(0, 10**9)) for _ in range(250)] + [(R(4001, 10**12), R(0, 10**9)) for _ in range(19750)]
    rnd.shuffle(it)
    T["t04"] = [case(it, 4000)]
    # 40 mixed
    c = []
    # the rules leave these ranges open, so each seed draws them
    wtop = rnd.choice([100, 250, 500])
    vtop = rnd.choice([1000, 10**6, 10**9])
    for _ in range(10):
        W = R(200, 500)
        c.append(case([(R(1, min(wtop, W)), R(0, vtop)) for _ in range(R(40, 80))], W))
    for _ in range(10):
        it = [(R(10**8, 10**12), R(0, 10)) for _ in range(R(40, 80))]
        c.append(case(it, sum(w for w, _ in it) * R(30, 70) // 100))
    for _ in range(10):
        it = [(R(10**10, 10**12), R(10**7, 10**9)) for _ in range(R(12, 26))]
        c.append(case(it, sum(w for w, _ in it) * R(30, 70) // 100))
    for _ in range(10):
        it = [(R(1, 10**12), R(0, 10**9)) for _ in range(R(50, 300))]
        c.append(case(it, R(sum(w for w, _ in it), 10**18)))
    T["t05"] = c
    # MITM 26, 28, 30
    c = []
    # which of the three is the correlated one, and how close "close to w / 1000" is, are open
    corr_n = rnd.choice([26, 28, 30])
    noise = rnd.choice([0, 10, 1000, 100000])
    for n in (26, 28, 30):
        it = []
        for _ in range(n):
            w = R(10**11, 10**12)
            v = w // 1000 + R(-noise, noise) if n == corr_n else R(10**8, 10**9)
            it.append((w, v))
        S = sum(w for w, _ in it)
        c.append(case(it, S * R(40, 60) // 100))
    T["t06"] = c
    # N 150 W 8000 v = w + 800 +- 5
    it = []
    for _ in range(150):
        w = R(1, 4000)
        it.append((w, w + 800 + R(-5, 5)))
    T["t07"] = [case(it, 8000)]
    # N 20000 W 60
    T["t08"] = [case([(R(1, 60), R(0, 10**9)) for _ in range(20000)], 60)]
    # 20 x N 80..120, W 500..800
    c = []
    for _ in range(20):
        W = R(500, 800)
        c.append(case([(R(1, W // 2), R(0, 10**6)) for _ in range(R(80, 120))], W))
    T["t09"] = c
    # 2 x N 500, values 1..4
    c = []
    for _ in range(2):
        it = [(R(10**9, 10**12), R(1, 4)) for _ in range(500)]
        c.append(case(it, sum(w for w, _ in it) * 3 // 10))
    T["t10"] = c
    for k, v in T.items():
        write(os.path.join(out, k + ".in"), v)


main()
