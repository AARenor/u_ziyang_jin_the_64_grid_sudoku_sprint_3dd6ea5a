import os

fr = int.from_bytes
# A grid is 81 groups of 16 bits: group c holds the 9-bit candidate mask of cell c
# (bit d is set while digit d+1 is possible). Constants are one grid wide.
L1 = ((1 << 1296) - 1) // 65535
KC = ((1 << 1296) - 1) // ((1 << 144) - 1)
K1 = 1 + (1 << 144) + (1 << 288)
K2 = 1 + (1 << 48) + (1 << 96)
K3 = 1 + (1 << 16) + (1 << 32)
K4 = 1 + (1 << 432) + (1 << 864)
KR = ((1 << 144) - 1) // 65535
KB = K3 * K1
HB = L1 << 15
M7 = L1 * 32767
MH0 = KC * 511
MV0 = KR * 511
MO = K2 * K4 * 511
MT = MO * K1
MTV = MV0 * K4
T2G = [v.to_bytes(2, "little") for v in range(512)].__getitem__
# Byte tables: grid text -> a given digit's bit in the low and high byte of a group.
TGL = bytes.maketrans(b"0123456789", b"\0\1\2\4\x08\x10\x20\x40\x80\0")
TGH = bytes.maketrans(b"0123456789", b"\0" * 9 + b"\1")
OT = bytes.maketrans(b"\0\1\2\4\x08\x10\x20\x40\x80", b"912345678")
# Unit scans: (cell step inside a triple, triple step, spread step) for rows, boxes, columns.
PAR = ((16, 48, 48), (16, 144, 144), (144, 432, 432))

# Cells are 0..80 row-major; a cell's candidates are a 9-bit mask (bit d = digit d+1).
RS = [set(range(r * 9, r * 9 + 9)) for r in range(9)]
CS = [set(range(k, 81, 9)) for k in range(9)]
BS = [{b // 3 * 27 + b % 3 * 3 + i * 9 + j for i in range(3) for j in range(3)} for b in range(9)]
PEERS = [tuple((RS[c // 9] | CS[c % 9] | BS[c // 27 * 3 + c % 9 // 3]) - {c}) for c in range(81)]
POP = [0]
for _d in range(9):
    POP += [x + 1 for x in POP]
# Scan cells from the end: this order needs far fewer search nodes than the forward one.
ORDER = range(80, -1, -1)


def tr(x, a):
    # OR over a cell and the two a bits (cells) after it
    return x | x >> a | x >> 2 * a


def spr(Y, a, b):
    # copy Y to 3x3 places: a, 2a and b, 2b apart
    Y |= Y << a | Y << 2 * a
    return Y | Y << b | Y << 2 * b


def hs(C, MH, MN, MV):
    # Hidden singles for all 27 units at once on one big integer. For every row,
    # box and column, o holds the digits seen in at least one cell of a triple, t
    # those seen in at least two, and the same combined over three triples; digits
    # seen exactly once are hidden singles. MH, MN and MV mark the first cell of
    # every row, box and column (repeated per grid). Returns the digits as bits of
    # their cells, plus the row triples and the column triples for claiming.
    X = 0
    for a, G in ((16, ((48, MH), (144, MN))), (144, ((432, MV),))):
        s1 = C >> a
        ab = C | s1
        s2 = C >> 2 * a
        o = ab | s2
        t = (C & s1) | (s2 & ab)
        if a == 16:
            H = o
        for b, M in G:
            o1 = o >> b
            o2 = o >> 2 * b
            oab = o | o1
            O = oab | o2
            T = t | (t >> b) | (t >> 2 * b) | (o & o1) | (o2 & oab)
            X |= spr((O ^ (O & T)) & M, a, b)
    return X, H, o


def full(cand, stack, left, cl=1):
    # Singles to a fixpoint. stack holds cells that just became solved.
    # Returns the number of unsolved cells left, -1 on contradiction.
    while True:
        # Naked singles: strike each solved cell's digit from its peers; cells that
        # become solved are appended to stack (the loop sees them).
        for c in stack:
            b = cand[c]
            for p in PEERS[c]:
                if cand[p] & b:
                    v = cand[p] ^ b
                    if not v:
                        return -1
                    cand[p] = v
                    if not v & (v - 1):
                        stack.append(p)
        left -= len(stack)
        if not left:
            return 0
        stack = []
        C = fr(b"".join(map(T2G, cand)), "little")
        X, H, o = hs(C, MH0, MO, MV0)
        e = ((C & ((C | HB) - L1)) + M7) & HB
        X &= C & (e - (e >> 15))
        if not X:
            if not cl:
                return left
            # Singles stall. Claiming: a digit confined to one box inside a row or
            # column is struck from the rest of that box. H and o are the row and
            # column triples (three cells in a line); u holds the digits of a triple
            # that appear nowhere else in its line.
            u = H & MT & ~((((H & (H >> 48)) | ((H >> 96) & (H | (H >> 48)))) & MH0) * K2)
            X = ((((u | (u >> 144) | (u >> 288)) & MO) * K1) & ~u) * K3
            u = o & MTV & ~((((o & (o >> 432)) | ((o >> 864) & (o | (o >> 432)))) & MV0) * K4)
            X |= ((((u | (u >> 16) | (u >> 32)) & MO) * K3) & ~u) * K1
            X &= C
            if not X:
                return left
            while X:
                low = X & -X
                X ^= low
                k = low.bit_length() - 1
                c = k >> 4
                v = cand[c] ^ (1 << (k & 15))
                if not v:
                    return -1
                cand[c] = v
                if not v & (v - 1):
                    stack.append(c)
            continue
        while X:
            low = X & -X
            X ^= low
            k = low.bit_length() - 1
            c = k >> 4
            v = cand[c]
            if not v & (v - 1):
                return -1
            cand[c] = 1 << (k & 15)
            stack.append(c)


def search(cand, left, k=4, order=ORDER):
    if not left:
        return cand
    best = 10
    bc = -1
    bs = -1
    for c in order:
        n = POP[cand[c]]
        if n == 2:
            # score a bivalue cell by the peers that share a digit with it, bivalue peers counting 8;
            # only the first four bivalue cells in scan order are scored (cheaper, no more search nodes)
            m = cand[c]
            sc = 0
            for p in PEERS[c]:
                if cand[p] & m:
                    sc += 1 + 7 * (POP[cand[p]] == 2)
            if sc > bs:
                bs = sc
                bc = c
            k -= 1
            if not k:
                break
        elif n < best and n > 2 and bs < 0:
            best = n
            bc = c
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


def main():
    name = os.listdir("/input")[0]
    data = open("/input/" + name, "rb").read().split()
    n = int(data[0])
    W = b"".join(data[1:1 + n])
    nb = 162 * n

    def rep(x):
        # A one-grid constant repeated for all n grids (a copy, not a big multiplication).
        return fr(x.to_bytes(162, "little") * n, "little")

    # Start state of all grids at once, on one integer. G holds the given digits,
    # E marks the empty cells. A unit holds each given digit once, so sums stand
    # in for ORs: sum a row, a column, a box, spread the unit sums back over
    # their cells and strike them from the candidates.
    ba = bytearray(nb)
    ba[::2] = W.translate(TGL)
    ba[1::2] = W.translate(TGH)
    G = fr(ba, "little")
    L1n = rep(L1)
    HBn = L1n << 15
    e = (G + L1n * 32767) & HBn
    E = (HBn ^ e) >> 15
    R = (((G * KR) & rep(KC * 511 << 128)) >> 128) * KR
    X = G + (G << 144) + (G << 288)
    X += (X << 432) + (X << 864)
    X = (X & rep(KR * 511 << 1152)) >> 1152
    X += (X << 144) + (X << 288)
    X += (X << 432) + (X << 864)
    P = G + (G << 16) + (G << 32)
    P = P + (P << 144) + (P << 288)
    C = (G | E * 511) & ~((R | X | (((P & rep(MO << 320)) >> 320) * KB)) ^ G)
    L7 = L1n * 32767
    MH = rep(MH0)
    MV = rep(MV0)
    MN = rep(MO)
    for w in "hnhnhnhnhnhnhnhnhnhnhn":
        if w == "n":
            # Naked singles for every solved cell of every grid at once. e flags (bit 15
            # of a group) the cells with several candidates.
            e = ((C & ((C | HBn) - L1n)) + L7) & HBn
            m = HBn ^ e
            S = C & (m - (m >> 15))
            D = 0
            for a, G in ((16, ((48, MH), (144, MN))), (144, ((432, MV),))):
                o = tr(S, a)
                for b, M in G:
                    D |= spr(tr(o, b) & M, a, b)
            C ^= C & (D ^ S)
            continue
        X = hs(C, MH, MN, MV)[0] & C
        m = (X + L7) & HBn
        C = (C & ~(m - (m >> 15))) | X
    # The last wave's e flags the cells that were unsolved when it began; those solved
    # since have not struck their digit from their peers yet and go on the stack.
    e2 = ((C & ((C | HBn) - L1n)) + L7) & HBn
    cb = C.to_bytes(nb, "little")
    eb = e.to_bytes(nb, "little")
    sb = (e & ~e2).to_bytes(nb, "little")
    fb = e2.to_bytes(nb, "little")
    txt = cb[::2].translate(OT)
    mv = memoryview(cb)
    out = []
    for q in range(n):
        if not fb.count(128, 162 * q, 162 * q + 162):
            out.append(txt[81 * q:81 * q + 81])
            continue
        cand = list(mv[162 * q:162 * q + 162].cast("H"))
        s81 = sb[162 * q + 1:162 * q + 162:2]
        stack = []
        i = s81.find(128)
        while i >= 0:
            stack.append(i)
            i = s81.find(128, i + 1)
        # The reference-style first guess: the first cell with the fewest candidates once
        # singles stall, highest digit first (the practice grids' search grids favour it).
        r = search(cand, full(cand, stack, eb[162 * q + 1:162 * q + 162:2].count(128), 0), 1, range(81))
        out.append(b"".join(map(T2G, r))[::2].translate(OT))
    out.append(b"")
    f = open("/output/" + name[:-3] + ".out", "wb")
    f.write(b"\n".join(out))
    f.close()


main()
os._exit(0)
