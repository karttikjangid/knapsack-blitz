import os


def cap_dp(ws, vs, W):
    # Packed (SWAR) DP over capacities: lane c holds the best value of a set of weight <= c.
    B = (sum(vs) + 1).bit_length() + 1
    ones = ((1 << (B * (W + 1))) - 1) // ((1 << B) - 1)
    H = ones << (B - 1)
    full = H - ones  # the data bits of every lane
    dp = 0
    sh = B - 1
    for w, v in zip(ws, vs):
        c = ((dp + v * ones) << (w * B)) & full
        t = ((dp | H) - c) & H  # guard set where dp >= c
        dp = c ^ ((dp ^ c) & (t - (t >> sh)))
    return dp >> (W * B)


def val_dp(ws, vs, W):
    # Packed DP over values: lane j holds the least weight of a set worth at least j.
    V = sum(vs)
    S = sum(ws) + 1
    B = (2 * S).bit_length() + 1
    ones = ((1 << (B * (V + 1))) - 1) // ((1 << B) - 1)
    H = ones << (B - 1)
    full = H - ones
    dp = (S * ones) ^ S  # lane 0 is 0, every other lane S (out of reach)
    sh = B - 1
    for w, v in zip(ws, vs):
        c = ((dp << (v * B)) & full) + w * ones
        t = ((c | H) - dp) & H  # guard set where c >= dp
        dp = c ^ ((dp ^ c) & (t - (t >> sh)))
    t = ((((W + 1) * ones) | H) - dp) & H  # guard set where dp <= W
    return t.bit_count() - 1


def mitm(ws, vs, W):
    from itertools import accumulate, compress, repeat
    from _operator import add, and_, gt, lshift, rshift, sub
    from _bisect import bisect_right
    n = len(ws)
    SH = (sum(vs) + 1).bit_length()
    msk = (1 << SH) - 1

    def front(a, b):
        # every subset of items a..b-1 as packed weight<<SH|value, sorted, dominated ones dropped
        L = [0]
        for i in range(a, b):
            d = (ws[i] << SH) | vs[i]
            L += list(map(add, L, repeat(d)))
            L.sort()  # two sorted runs: timsort merges them in one pass
        V = list(map(and_, L, repeat(msk)))
        M = list(accumulate(V, max))
        M.insert(0, -1)
        return list(compress(L, map(gt, V, M)))

    A = front(0, n >> 1)
    Bk = front(n >> 1, n)
    Bv = list(map(and_, Bk, repeat(msk)))
    k = bisect_right(A, (W << SH) | msk)
    A = A[:k]
    r = map(sub, repeat(W), map(rshift, A, repeat(SH)))
    q = map(bisect_right, repeat(Bk), map(add, map(lshift, r, repeat(SH)), repeat(msk)))
    return max(map(add, map(and_, A, repeat(msk)), map(Bv.__getitem__, map(sub, q, repeat(1)))))


def core(ws, vs, W):
    # Exact answer for items that all have weight <= W and do not all fit.
    n = len(ws)
    V = sum(vs)
    cw = n * W
    cv = n * V
    if n <= 34 and (40 << (n >> 1)) < min(cw, cv):
        return mitm(ws, vs, W)
    if cw <= cv:
        return cap_dp(ws, vs, W)
    return val_dp(ws, vs, W)


def reduce_solve(ws, vs, W):
    # Lagrangian fixing at the critical ratio v_b/w_b, in exact integers.
    from itertools import accumulate, repeat
    from _operator import mul, sub, truediv
    from _bisect import bisect_right
    n = len(ws)
    rat = list(map(truediv, vs, ws))
    order = sorted(range(n), key=rat.__getitem__, reverse=True)
    sw = [ws[i] for i in order]
    sv = [vs[i] for i in order]
    pw = list(accumulate(sw))
    b = bisect_right(pw, W)  # break item: the first that does not fit
    wb = sw[b]
    vb = sv[b]
    lb = sum(sv[:b])
    room = W - (pw[b - 1] if b else 0)
    for j in range(b + 1, n):
        if sw[j] <= room:
            room -= sw[j]
            lb += sv[j]
    d = list(map(sub, map(mul, vs, repeat(wb)), map(mul, ws, repeat(vb))))
    ub = vb * W + sum([x for x in d if x > 0])
    g = ub - (lb + 1) * wb
    if g < 0:
        return lb
    ng = -g
    keep = [i for i in range(n) if ng <= d[i] <= g]
    base = 0
    room = W
    for i in range(n):
        if d[i] > g:
            base += vs[i]
            room -= ws[i]
    cw = [ws[i] for i in keep]
    cv = [vs[i] for i in keep]
    k = [i for i in range(len(cw)) if cw[i] <= room]
    if len(k) < len(cw):
        cw = [cw[i] for i in k]
        cv = [cv[i] for i in k]
    if not cw:
        return max(lb, base)
    if sum(cw) <= room:
        return max(lb, base + sum(cv))
    return max(lb, base + core(cw, cv, room))


def solve(N, W, t, p):
    if N == 0 or W == 0:
        return 0
    e = p + 2 * N
    if N * 1000000000000 <= W:
        return sum(map(int, t[p + 1:e:2]))
    ws = list(map(int, t[p:e:2]))
    vs = list(map(int, t[p + 1:e:2]))
    if sum(ws) <= W:
        return sum(vs)
    if max(ws) > W:
        k = [i for i in range(N) if ws[i] <= W]
        ws = [ws[i] for i in k]
        vs = [vs[i] for i in k]
        if sum(ws) <= W:
            return sum(vs)
    n = len(ws)
    if n * W <= 4000:
        return cap_dp(ws, vs, W)
    return reduce_solve(ws, vs, W)


def main():
    import sys
    a = sys.argv
    if len(a) > 2:
        src, dst = a[1], a[2]
    else:
        name = os.listdir('/input')[0]
        src = '/input/' + name
        dst = '/output/' + name[:-3] + '.out'
    fd = os.open(src, os.O_RDONLY)
    chunks = []
    while True:
        b = os.read(fd, 1 << 22)
        if not b:
            break
        chunks.append(b)
    os.close(fd)
    t = b''.join(chunks).split()
    T = int(t[0])
    p = 1
    out = []
    for _ in range(T):
        N = int(t[p])
        W = int(t[p + 1])
        p += 2
        out.append(str(solve(N, W, t, p)))
        p += 2 * N
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, ('\n'.join(out) + '\n').encode())
    os.close(fd)
    os._exit(0)


main()
