"""Slow, plain reference: picks a textbook method per case and writes the answers.

usage: python3 tools/ref.py <in> <out>
"""
import sys
from bisect import bisect_right


def by_cap(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        for c in range(W, w - 1, -1):
            x = dp[c - w] + v
            if x > dp[c]:
                dp[c] = x
    return dp[W]


def by_val(items, W):
    V = sum(v for _, v in items)
    INF = float("inf")
    dp = [0] + [INF] * V
    for w, v in items:
        for j in range(V, v - 1, -1):
            x = dp[j - v] + w
            if x < dp[j]:
                dp[j] = x
    return max(j for j in range(V + 1) if dp[j] <= W)


def by_halves(items, W):
    h = len(items) // 2

    def subsets(part):
        out = [(0, 0)]
        for w, v in part:
            out += [(a + w, b + v) for a, b in out]
        out.sort()
        ws, best, m = [], [], -1
        for a, b in out:
            m = max(m, b)
            ws.append(a)
            best.append(m)
        return ws, best

    bw, bb = subsets(items[h:])
    res = 0
    for a, b in [(0, 0)] + []:
        pass
    left = [(0, 0)]
    for w, v in items[:h]:
        left += [(a + w, b + v) for a, b in left]
    for a, b in left:
        if a <= W:
            k = bisect_right(bw, W - a) - 1
            res = max(res, b + bb[k])
    return res


def solve(W, items):
    items = [(w, v) for w, v in items if w <= W]
    if sum(w for w, _ in items) <= W:
        return sum(v for _, v in items)
    n = len(items)
    V = sum(v for _, v in items)
    if n <= 30 and (1 << (n // 2)) < min(n * W, n * V + 1):
        return by_halves(items, W)
    if n * W <= n * V:
        return by_cap(items, W)
    return by_val(items, W)


def main():
    t = open(sys.argv[1]).read().split()
    p = 1
    out = []
    for _ in range(int(t[0])):
        N, W = int(t[p]), int(t[p + 1])
        p += 2
        items = [(int(t[p + 2 * i]), int(t[p + 2 * i + 1])) for i in range(N)]
        p += 2 * N
        out.append(str(solve(W, items)))
    open(sys.argv[2], "w").write("\n".join(out) + "\n")


main()
