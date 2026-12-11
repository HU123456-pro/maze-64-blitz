import os

# '#' and '\n' become 0 bits, every open cell ('.', 'S', 'E') a 1 bit.
BIT_TABLE = bytes(48 if i in (35, 10) else 49 for i in range(256))
# For the cell-by-cell search, row breaks become walls.
GRID_TABLE = bytes(35 if i == 10 else i for i in range(256))


def deque_block(r, c, block):
    """Breadth-first search over a flat padded grid.

    The block already carries one pad column (its line breaks, turned
    into walls), and a wall row is added above and below, so neighbour
    offsets never wrap and need no bounds checks.  Visited cells are
    overwritten with '#'.  A lone frontier cell is walked directly
    along its corridor instead of going through layer lists.
    """
    w = c + 1
    grid = bytearray(b"#" * w)
    grid += block.translate(GRID_TABLE)
    grid += b"#" * w
    s = grid.find(83)  # 'S'
    grid[s] = 35
    g = grid
    frontier = [s]
    dist = 0
    while frontier:
        if len(frontier) == 1:
            p = frontier[0]
            while True:
                nxt = -1
                branch = None
                for n in (p - 1, p + 1, p - w, p + w):
                    v = g[n]
                    if v != 35:
                        if v == 69:  # 'E'
                            return dist + 1
                        if nxt < 0:
                            nxt = n
                        elif branch is None:
                            branch = [nxt, n]
                        else:
                            branch.append(n)
                if branch is not None:
                    dist += 1
                    for n in branch:
                        g[n] = 35
                    frontier = branch
                    break
                if nxt < 0:
                    return -1
                g[nxt] = 35
                p = nxt
                dist += 1
            continue
        dist += 1
        nxt = []
        append = nxt.append
        for p in frontier:
            n = p - 1
            v = g[n]
            if v != 35:
                if v == 69:
                    return dist
                g[n] = 35
                append(n)
            n = p + 1
            v = g[n]
            if v != 35:
                if v == 69:
                    return dist
                g[n] = 35
                append(n)
            n = p - w
            v = g[n]
            if v != 35:
                if v == 69:
                    return dist
                g[n] = 35
                append(n)
            n = p + w
            v = g[n]
            if v != 35:
                if v == 69:
                    return dist
                g[n] = 35
                append(n)
        frontier = nxt
    return -1


def solve(data):
    nl = data.find(10)
    t = int(data[:nl])
    pos = nl + 1
    out = []
    for _ in range(t):
        nl = data.find(10, pos)
        sp = data.find(32, pos)
        r = int(data[pos:sp])
        c = int(data[sp + 1:nl])
        pos = nl + 1
        end = pos + r * (c + 1)
        block = data[pos:end]
        pos = end
        cells = r * c
        # Corridor mazes (about half walls) are cheaper cell by cell;
        # a strided sample estimates the wall fraction.  Everything
        # else uses bit-parallel search below, which also catches
        # wide corridors at its checkpoint and falls back here.
        if cells > 6000:
            sample = block[::7]
            if sample.count(35) * 200 > len(sample) * 97:
                out.append(deque_block(r, c, block))
                continue
        # Bit-parallel bidirectional BFS: the whole maze is one big
        # integer, one bit per cell plus a zero pad bit per row (the
        # line break), so shifting the frontier by 1 or by the row
        # width expands it in all four directions at once and the
        # pad bits stop rows wrapping into each other.  free_a/free_b
        # hold the open cells each side has not visited yet.
        w = c + 1
        n = r * w
        free = int(block.translate(BIT_TABLE), 2)
        s = 1 << (n - 1 - block.find(83))
        e = 1 << (n - 1 - block.find(69))
        fa = s
        fb = e
        va = s
        vb = e
        free_a = free ^ s
        free_b = free ^ e
        da = db = 0
        ans = -1
        while fa and fb:
            da += 1
            fa = ((fa << 1) | (fa >> 1) | (fa << w) | (fa >> w)) & free_a
            if fa & vb:
                ans = da + db
                break
            va |= fa
            free_a ^= fa
            if not fa:
                break
            db += 1
            fb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & free_b
            if fb & va:
                ans = da + db
                break
            vb |= fb
            free_b ^= fb
            # A frontier that stays tiny while almost nothing has
            # been visited means a long corridor: restarting with
            # the cell search beats thousands of big-int shifts.
            if (da & 63 == 0 and cells > 3000
                    and fa.bit_count() + fb.bit_count() <= 8
                    and (va.bit_count() + vb.bit_count()) * 12
                    < free.bit_count()):
                ans = deque_block(r, c, block)
                break
        out.append(ans)
    return ("\n".join(map(str, out)) + "\n").encode()


def main():
    name = os.listdir(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))[0]
    with open(os.environ.get("MAKEFUN_INPUT_DIR", "/input") + "/" + name, "rb") as f:
        data = f.read()
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output") + "/" + out_name, "wb") as f:
        f.write(solve(data))


if __name__ == "__main__":
    main()
