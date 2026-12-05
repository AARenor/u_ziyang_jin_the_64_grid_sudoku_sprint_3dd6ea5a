import os, gc
from operator import itemgetter

gc.disable()

# Cells are 0..80 row-major; a cell's candidates are a 9-bit mask.
ROW = [c // 9 for c in range(81)]
COL = [c % 9 for c in range(81)]
BOX = [c // 27 * 3 + c % 9 // 3 for c in range(81)]
ROWS = [tuple(range(r * 9, r * 9 + 9)) for r in range(9)]
COLS = [tuple(range(k, 81, 9)) for k in range(9)]
BOXES = [tuple(r * 9 + k for r in range(b // 3 * 3, b // 3 * 3 + 3)
               for k in range(b % 3 * 3, b % 3 * 3 + 3)) for b in range(9)]
UNITS = ROWS + COLS + BOXES
GET = [(itemgetter(*u), u) for u in UNITS]
PEERS = [tuple([x for x in ROWS[ROW[c]] if x != c]
               + [x for x in COLS[COL[c]] if x != c]
               + [x for x in BOXES[BOX[c]] if ROW[x] != ROW[c] and COL[x] != COL[c]])
         for c in range(81)]
POP = [bin(i).count("1") for i in range(512)]
CH = {1 << i: str(i + 1) for i in range(9)}
BIT = {str(i + 1): 1 << i for i in range(9)}
ORDER = list(range(80, -1, -1))


def naked(cand, stack):
    # naked singles: returns the number of cells settled, -1 on contradiction
    n = 0
    while stack:
        c = stack.pop()
        n += 1
        b = cand[c]
        for p in PEERS[c]:
            v = cand[p]
            if v & b:
                v ^= b
                if not v:
                    return -1
                cand[p] = v
                if not v & (v - 1):
                    stack.append(p)
    return n


def hidden(cand, stack):
    # hidden singles, one pass over the 27 units; False on contradiction
    for ig, u in GET:
        a, b, c, d, e, f, g, h, i = ig(cand)
        o = a | b
        t = a & b
        t |= o & c
        o |= c
        t |= o & d
        o |= d
        t |= o & e
        o |= e
        t |= o & f
        o |= f
        t |= o & g
        o |= g
        t |= o & h
        o |= h
        t |= o & i
        o |= i
        if o != 511:
            return False
        h = o ^ t
        while h:
            b = h & -h
            h ^= b
            for c in u:
                if cand[c] & b:
                    if cand[c] != b:
                        cand[c] = b
                        stack.append(c)
                    break
    return True


def search(cand):
    best = 10
    bc = -1
    for c in ORDER:
        n = POP[cand[c]]
        if 1 < n < best:
            best = n
            bc = c
            if n == 2:
                break
    if bc < 0:
        return cand
    v = cand[bc]
    while v:
        b = v & -v
        v ^= b
        nc = cand[:]
        nc[bc] = b
        if naked(nc, [bc]) >= 0:
            r = search(nc)
            if r:
                return r
    return None


def solve(line):
    R = [0] * 9
    C = [0] * 9
    B = [0] * 9
    done = 0
    for i, ch in enumerate(line):
        if ch != "0":
            b = BIT[ch]
            R[ROW[i]] |= b
            C[COL[i]] |= b
            B[BOX[i]] |= b
            done += 1
    cand = []
    stack = []
    for i, ch in enumerate(line):
        if ch == "0":
            v = 511 & ~(R[ROW[i]] | C[COL[i]] | B[BOX[i]])
            if not v & (v - 1):
                stack.append(i)
            cand.append(v)
        else:
            cand.append(BIT[ch])
    done_target = 81 - done
    while True:
        n = naked(cand, stack)
        if n < 0:
            return None
        done_target -= n
        if done_target == 0:
            return cand
        if not hidden(cand, stack):
            return None
        if not stack:
            break
    return search(cand)


def main():
    name = [x for x in os.listdir("/input") if x.endswith(".in")][0]
    with open("/input/" + name) as f:
        data = f.read().split()
    out = []
    for line in data[1:1 + int(data[0])]:
        r = solve(line)
        out.append("".join([CH[v] for v in r]))
    with open("/output/" + name[:-3] + ".out", "w") as f:
        f.write("\n".join(out) + "\n")


main()
