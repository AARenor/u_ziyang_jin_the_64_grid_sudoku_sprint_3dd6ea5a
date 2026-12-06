from os import listdir

R = range(81)
UN = [[r * 9 + c for c in range(9)] for r in range(9)]
UN += [[r * 9 + c for r in range(9)] for c in range(9)]
UN += [[(b // 3 * 3 + i // 3) * 9 + b % 3 * 3 + i % 3 for i in range(9)] for b in range(9)]
PE = [tuple({x for u in UN if c in u for x in u} - {c}) for c in R]
UM = [sum(1 << i for i in range(27) if c in UN[i]) for c in R]
PC = [bin(i).count("1") for i in range(512)]
LOG = {1 << i: i for i in range(9)}


def prop(cand, q, dirty, PE=PE, UM=UM, UN=UN):
    while True:
        while q:
            c = q.pop()
            b = cand[c]
            for p in PE[c]:
                m = cand[p]
                if m & b:
                    m ^= b
                    if not m:
                        return False
                    cand[p] = m
                    dirty |= UM[p]
                    if not m & (m - 1):
                        q.append(p)
        if not dirty:
            return True
        b = dirty & -dirty
        dirty ^= b
        u = UN[b.bit_length() - 1]
        once = twice = 0
        for c in u:
            m = cand[c]
            twice |= once & m
            once |= m
        if once != 511:
            return False
        u1 = once ^ twice
        while u1:
            b = u1 & -u1
            u1 ^= b
            for c in u:
                if cand[c] & b:
                    if cand[c] != b:
                        cand[c] = b
                        q.append(c)
                        dirty |= UM[c]
                    break
            else:
                return False


def search(cand):
    best = 10
    bw = -1
    for c in R:
        m = cand[c]
        n = PC[m]
        if 1 < n <= best:
            w = 0
            for p in PE[c]:
                if cand[p] & m:
                    w += 1
            if n < best or w > bw:
                best = n
                bw = w
                bc = c
    if best == 10:
        return cand
    m = cand[bc]
    while m:
        b = m & -m
        m ^= b
        nc = cand[:]
        nc[bc] = b
        if prop(nc, [bc], UM[bc]):
            r = search(nc)
            if r:
                return r
    return None


def solve(s):
    cand = [(1 << (int(ch) - 1)) if ch != "0" else 511 for ch in s]
    q = [c for c in R if cand[c] != 511]
    if not prop(cand, q, 134217727):
        return None
    cand = search(cand)
    return "".join([str(LOG[m] + 1) for m in cand])


def main():
    f = listdir("/input")[0]
    L = open("/input/" + f).read().split()
    out = [solve(s) for s in L[1 : int(L[0]) + 1]]
    open("/output/" + f[:-3] + ".out", "w").write("\n".join(out) + "\n")


main()
