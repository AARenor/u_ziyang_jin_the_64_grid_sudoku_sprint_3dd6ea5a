import os, gc
from array import array

gc.disable()
fr = int.from_bytes

# Constants for the big-integer hidden-single scan: a grid is 81 groups of 16 bits,
# group c holds the 9-bit candidate mask of cell c.
KR = fr(b'\1\0' * 9, 'little')
KC = fr((b'\1' + b'\0' * 17) * 9, 'little')
KB = (1 + (1 << 16) + (1 << 32)) * (1 + (1 << 144) + (1 << 288))
HB = fr(b'\0\x80' * 81, 'little')
M7 = fr(b'\xff\x7f' * 81, 'little')
L1 = fr(b'\1\0' * 81, 'little')
z18 = b'\0' * 18
MH0 = fr((b'\xff\x01' + b'\0\0' * 8) * 9, 'little')
MV0 = fr(b'\xff\x01' * 9 + b'\0\0' * 72, 'little')
MO = fr((b'\xff\x01\0\0\0\0' * 3 + z18 * 2) * 3, 'little')

# Cells are 0..80 row-major; a cell's candidates are a 9-bit mask (bit d = digit d+1).
ROW = [c // 9 for c in range(81)]
COL = [c % 9 for c in range(81)]
BOX = [c // 27 * 3 + c % 9 // 3 for c in range(81)]
ROWS = [tuple(range(r * 9, r * 9 + 9)) for r in range(9)]
COLS = [tuple(range(k, 81, 9)) for k in range(9)]
BOXES = [tuple(r * 9 + k for r in range(b // 3 * 3, b // 3 * 3 + 3)
               for k in range(b % 3 * 3, b % 3 * 3 + 3)) for b in range(9)]
PEERS = [tuple([x for x in ROWS[ROW[c]] if x != c]
               + [x for x in COLS[COL[c]] if x != c]
               + [x for x in BOXES[BOX[c]] if ROW[x] != ROW[c] and COL[x] != COL[c]])
         for c in range(81)]
POP = [0]
for _d in range(9):
    POP += [x + 1 for x in POP]
CH = {1 << i: str(i + 1) for i in range(9)}
CHG = CH.__getitem__
BIT = {str(i + 1): 1 << i for i in range(9)}
# Scan cells from the end and try big digits first: this order needs far fewer
# search nodes than the forward one on the practice grids.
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
    # Hidden singles for all 27 units at once on one big integer. For every
    # row, column and box, o holds the digits seen in at least one cell and t
    # the digits seen in at least two; o without t is a digit with one place.
    C = fr(array('H', cand), 'little')
    s1 = C >> 16
    ab = C | s1
    s2 = C >> 32
    o = ab | s2
    t = (C & s1) | (s2 & ab)
    o1 = o >> 48
    o2 = o >> 96
    oab = o | o1
    O = oab | o2
    T = t | (t >> 48) | (t >> 96) | (o & o1) | (o2 & oab)
    X = ((O ^ (O & T)) & MH0) * KR
    o1 = o >> 144
    o2 = o >> 288
    oab = o | o1
    O = oab | o2
    T = t | (t >> 144) | (t >> 288) | (o & o1) | (o2 & oab)
    X |= ((O ^ (O & T)) & MO) * KB
    s1 = C >> 144
    ab = C | s1
    s2 = C >> 288
    o = ab | s2
    t = (C & s1) | (s2 & ab)
    o1 = o >> 432
    o2 = o >> 864
    oab = o | o1
    O = oab | o2
    T = t | (t >> 432) | (t >> 864) | (o & o1) | (o2 & oab)
    X |= ((O ^ (O & T)) & MV0) * KC
    e = (((C & ((C | HB) - L1)) + M7) & HB)
    X &= C & (e - (e >> 15))
    while X:
        low = X & -X
        X ^= low
        k = low.bit_length() - 1
        c = k >> 4
        v = cand[c]
        if not v & (v - 1):
            return 1
        cand[c] = 1 << (k & 15)
        stack.append(c)
    return 0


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
        if hidden(cand, stack):
            return -1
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
    name = os.listdir("/input")[0]
    data = open("/input/" + name).read().split()
    out = ["".join(map(CHG, solve(line))) for line in data[1:1 + int(data[0])]]
    open("/output/" + name[:-3] + ".out", "w").write("\n".join(out) + "\n")


main()
os._exit(0)
