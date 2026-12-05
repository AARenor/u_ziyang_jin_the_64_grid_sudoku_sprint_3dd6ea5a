import os, gc
from _operator import itemgetter

gc.disable()

# Cells are 0..80 row-major; a cell's candidates are a 9-bit mask (bit d = digit d+1).
ROW = [c // 9 for c in range(81)]
COL = [c % 9 for c in range(81)]
BOX = [c // 27 * 3 + c % 9 // 3 for c in range(81)]
ROWS = [tuple(range(r * 9, r * 9 + 9)) for r in range(9)]
COLS = [tuple(range(k, 81, 9)) for k in range(9)]
BOXES = [tuple(r * 9 + k for r in range(b // 3 * 3, b // 3 * 3 + 3)
               for k in range(b % 3 * 3, b % 3 * 3 + 3)) for b in range(9)]
GET = [(itemgetter(*u), u) for u in ROWS + COLS + BOXES]
PEERS = [tuple([x for x in ROWS[ROW[c]] if x != c]
               + [x for x in COLS[COL[c]] if x != c]
               + [x for x in BOXES[BOX[c]] if ROW[x] != ROW[c] and COL[x] != COL[c]])
         for c in range(81)]

# POP[m]: bits of m.  EX[m]: one nibble per digit, +1 for each digit of a mask with
# several bits, +3 for the digit of a solved cell (single bit).
POP = [0]
EX = [0]
for _d in range(9):
    POP += [x + 1 for x in POP]
    EX += [x + (1 << 4 * _d) for x in EX]
for _d in range(9):
    EX[1 << _d] = 3 << 4 * _d
EXG = EX.__getitem__
N1 = 0x111111111
HI = 0x888888888
L7 = 0x777777777
CH = {1 << i: str(i + 1) for i in range(9)}
CHG = CH.__getitem__
BIT = {str(i + 1): 1 << i for i in range(9)}
# Scan cells from the end and try big digits first: the practice grids are
# hard for the opposite order, so this order needs far fewer nodes.
ORDER = list(range(80, -1, -1))


def naked(cand, stack):
    # Naked singles: every cell in stack is solved, strike its digit from its peers.
    # Cells that become solved are appended (the loop sees them).
    # Returns the number of cells processed, -1 on contradiction.
    for c in stack:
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
    return len(stack)


def hidden(cand, stack):
    # Hidden singles, one pass over the 27 units. A digit with nibble count 1 has
    # exactly one unsolved cell in the unit and is not solved there yet.
    for ig, u in GET:
        z = sum(map(EXG, ig(cand))) ^ N1
        if (z - N1) & ~z & HI:
            m = HI ^ ((((z & L7) + L7) | z) & HI)
            while m:
                low = m & -m
                m ^= low
                b = 1 << (low.bit_length() >> 2) - 1
                for c in u:
                    if cand[c] & b:
                        if cand[c] != b:
                            cand[c] = b
                            stack.append(c)
                        break


def full(cand, stack, left):
    # Singles to a fixpoint. Returns the number of unsolved cells left, -1 on contradiction.
    while True:
        n = naked(cand, stack)
        if n < 0:
            return -1
        left -= n
        if not left:
            return 0
        stack = []
        hidden(cand, stack)
        if not stack:
            return left


def search(cand, left):
    if not left:
        return cand
    best = 10
    bc = -1
    for c in ORDER:
        n = POP[cand[c]]
        if 1 < n < best:
            best = n
            bc = c
            if n == 2:
                break
    v = cand[bc]
    while v:
        b = 1 << v.bit_length() - 1
        v ^= b
        nc = cand[:]
        nc[bc] = b
        r = full(nc, [bc], left)
        if r >= 0:
            r = search(nc, r)
            if r:
                return r
    return None


def solve(line):
    R = [0] * 9
    C = [0] * 9
    B = [0] * 9
    left = 81
    for i, ch in enumerate(line):
        if ch != "0":
            b = BIT[ch]
            R[ROW[i]] |= b
            C[COL[i]] |= b
            B[BOX[i]] |= b
            left -= 1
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
    return search(cand, full(cand, stack, left))


def main():
    name = [x for x in os.listdir("/input") if x.endswith(".in")][0]
    with open("/input/" + name) as f:
        data = f.read().split()
    out = []
    for line in data[1:1 + int(data[0])]:
        out.append("".join(map(CHG, solve(line))))
    with open("/output/" + name[:-3] + ".out", "w") as f:
        f.write("\n".join(out) + "\n")


main()
