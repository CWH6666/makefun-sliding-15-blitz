"""Walking Distance — optimal single-tile slide counts for the 15-puzzle."""

import sys
from bisect import bisect_left
from collections import deque
from time import perf_counter


SQUARES = range(16)
NEIGHBORS = tuple(
    tuple(q for q in (p + 4, p + 1, p - 4, p - 1)
          if 0 <= q < 16 and (abs(q - p) == 4 or q // 4 == p // 4))
    for p in SQUARES
)
DIST = tuple(
    tuple(abs(p // 4 - (t - 1) // 4) + abs(p % 4 - (t - 1) % 4)
          for p in SQUARES)
    for t in SQUARES
)
LINES = tuple(tuple(range(i, i + 4)) for i in range(0, 16, 4)) + tuple(
    tuple(range(i, 16, 4)) for i in range(4)
)
TT_SIZE = 65536


def conflict(board, line):
    # At most len(tails) tiles can stay in this line throughout the solve.
    # Row penalties pay for vertical moves, columns horizontal.
    tails = []
    count = 0
    for pos in LINES[line]:
        goal = board[pos] - 1
        if goal < 0 or (goal // 4 if line < 4 else 4 + goal % 4) != line:
            continue
        count += 1
        i = bisect_left(tails, goal)
        if i == len(tails):
            tails.append(goal)
        else:
            tails[i] = goal
    return (count - len(tails)) * 2


class Escalate(Exception):
    pass


def shallow(board, blank, md, penalties, limit):
    board = board.copy()
    packed = sum(t << (4 * p) for p, t in enumerate(board))
    deadline = perf_counter() + 0.012
    expanded = 0

    def visit(z, prev, key, distance, extra, left):
        nonlocal expanded
        if not distance:
            return True
        if seen.get(key, -1) >= left:
            return False
        seen[key] = left
        expanded += 1
        if expanded % 256 == 0 and (expanded >= 8192 or perf_counter() >= deadline):
            raise Escalate
        left -= 1
        for p in NEIGHBORS[z]:
            if p == prev:
                continue
            tile = board[p]
            costs = DIST[tile]
            new_md = distance + costs[z] - costs[p]
            if new_md > left:
                continue
            # Only the line entered or left can change its penalty. Within
            # the perpendicular line the relative order has not changed.
            if abs(p - z) == 4:
                line = (tile - 1) // 4
                changed = line == p // 4 or line == z // 4
            else:
                line = 4 + (tile - 1) % 4
                changed = line == 4 + p % 4 or line == 4 + z % 4
            board[z], board[p] = tile, 0
            new_extra = extra
            if changed:
                old = penalties[line]
                penalties[line] = conflict(board, line)
                new_extra += penalties[line] - old
            if new_md + new_extra <= left:
                child = key ^ (tile << (4 * z)) ^ (tile << (4 * p))
                if visit(p, z, child, new_md, new_extra, left):
                    return True
            if changed:
                penalties[line] = old
            board[p], board[z] = tile, 0
        return False

    try:
        while True:
            seen = {}
            if visit(blank, -1, packed, md, sum(penalties), limit):
                return limit, True
            limit += 2
    except Escalate:
        return limit, False


def line_key(board, column):
    # Sixteen 3-bit counters for (current line, goal line), plus blank line.
    code = 0
    for p, tile in enumerate(board):
        line = p % 4 if column else p // 4
        if tile:
            goal = (tile - 1) % 4 if column else (tile - 1) // 4
            code += 4 << (3 * (4 * line + goal))
        else:
            code += line
    return code


def walking_distance():
    # One reverse BFS covers both axes. Each node holds its eight possible
    # successors (four goal lines in each direction) and its distance.
    root = line_key([*range(1, 16), 0], False)
    nodes = {root: [None] * 8 + [0]}
    queue = [root]
    for code in queue:
        node = nodes[code]
        z = code & 3
        for line, base in ((z - 1, 0), (z + 1, 4)):
            if not 0 <= line < 4:
                continue
            for goal in range(4):
                shift = 2 + 3 * (4 * line + goal)
                if (code >> shift) & 7:
                    child = (code - (1 << shift) + (4 << (3 * (4 * z + goal)))
                             + line - z)
                    target = nodes.get(child)
                    if target is None:
                        nodes[child] = target = [None] * 8 + [node[8] + 1]
                        queue.append(child)
                    node[base + goal] = target
    return nodes


# Each group occupies one 16-bit field in a packed tile-to-position map.
GROUPS = ((1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 13, 14), (11, 12, 15))
TRANSPOSE = tuple(i % 4 * 4 + i // 4 for i in SQUARES)


def region(mask, blank, regions):
    """Contract zero-cost blank moves among squares outside a pattern."""
    by_blank = regions[mask]
    if by_blank is None:
        regions[mask] = by_blank = [None] * 16
    if by_blank[blank] is not None:
        return by_blank[blank]
    cells = [blank]
    edges = []
    component = cells, edges
    by_blank[blank] = component
    for cell in cells:
        for p in NEIGHBORS[cell]:
            if mask & (1 << p):
                edges.append((p, p ^ cell, mask ^ (1 << p) ^ (1 << cell)))
            elif by_blank[p] is None:
                by_blank[p] = component
                cells.append(p)
    return component


def pattern_database(group, regions):
    size = 1 << (4 * len(group))
    table = [bytearray([255]) * size for _ in SQUARES]
    root = sum((t - 1) << (4 * i) for i, t in enumerate(group))
    mask = sum(1 << (t - 1) for t in group)
    cells, edges = region(mask, 15, regions)
    for cell in cells:
        table[cell][root] = 0
    queue = deque([(root, edges, 1)])
    while queue:
        key, edges, distance = queue.popleft()
        a, b, c = key & 15, (key >> 4) & 15, (key >> 8) & 15
        for p, delta, mask in edges:
            shift = 0 if p == a else 4 if p == b else 8 if p == c else 12
            child = key ^ (delta << shift)
            if table[p][child] != 255:
                continue
            cells, new_edges = region(mask, p, regions)
            for cell in cells:
                table[cell][child] = distance
            queue.append((child, new_edges, distance + 1))
    return table


def hard_tables():
    wd = walking_distance()
    regions = [None] * (1 << 16)
    patterns = [pattern_database(group, regions) for group in GROUPS]
    shifts = [0] * 16
    for index, group in enumerate(GROUPS):
        for i, tile in enumerate(group):
            shifts[tile] = 16 * index + 4 * i

    # Diagonal reflection fixes the goal blank. Relabel tiles by their
    # reflected goals to reuse the same four databases.
    reflected = [0] + [shifts[TRANSPOSE[t - 1] + 1] for t in range(1, 16)]
    moves = []
    for z in SQUARES:
        options = []
        for p in NEIGHBORS[z]:
            vertical = abs(z - p) == 4
            update = [None]
            for t in range(1, 16):
                s, r = shifts[t], reflected[t]
                normal = patterns[s // 16]
                mirror = patterns[r // 16]
                axis = (t - 1) // 4 if vertical else (t - 1) % 4
                update.append((
                    axis + (4 if p > z else 0),
                    (p ^ z) << s, s & ~15, normal[z], normal[p],
                    (TRANSPOSE[p] ^ TRANSPOSE[z]) << r, r & ~15,
                    mirror[TRANSPOSE[z]], mirror[TRANSPOSE[p]],
                ))
            options.append((p, vertical, update))
        moves.append(options)
    return wd, patterns, shifts, reflected, moves


_tables = None


def hard(board, blank, limit):
    global _tables
    if _tables is None:
        _tables = hard_tables()
    wd, patterns, shifts, reflected, moves = _tables
    row = wd[line_key(board, False)]
    col = wd[line_key(board, True)]
    state = sum(p << shifts[t] for p, t in enumerate(board) if t)
    mirror = sum(TRANSPOSE[p] << reflected[t] for p, t in enumerate(board) if t)
    cost = sum(db[blank][(state >> (16 * i)) & 65535] for i, db in enumerate(patterns))
    other = sum(db[TRANSPOSE[blank]][(mirror >> (16 * i)) & 65535]
                for i, db in enumerate(patterns))
    limit = max(limit, row[8] + col[8], cost, other)

    def visit(z, prev, key, flip, rows, cols, h, k, left):
        if not h:
            return True
        if seen.get(key, -1) >= left:
            return False
        if len(seen) >= TT_SIZE:
            seen.clear()
        seen[key] = left
        left -= 1
        for p, vertical, update in moves[z]:
            if p == prev:
                continue
            tile = board[p]
            index, delta, shift, before, after, diff, offset, old, new = update[tile]
            if vertical:
                xr, xc = rows[index], cols
            else:
                xr, xc = rows, cols[index]
            if xr[8] + xc[8] > left:
                continue
            # A move is free in the three unaffected patterns, including
            # any change of blank position inside their connected regions.
            child = key ^ delta
            nh = h + after[(child >> shift) & 65535] - before[(key >> shift) & 65535]
            if nh > left:
                continue
            reflected_child = flip ^ diff
            nk = k + new[(reflected_child >> offset) & 65535] - old[(flip >> offset) & 65535]
            if nk > left:
                continue
            board[z], board[p] = tile, 0
            if visit(p, z, child, reflected_child, xr, xc, nh, nk, left):
                return True
            board[p], board[z] = tile, 0
        return False

    while True:
        seen = {}
        if visit(blank, -1, state, mirror, row, col, cost, other, limit):
            return limit
        limit += 2


def solve(board):
    blank = board.index(0)
    tiles = [t for t in board if t]
    inversions = sum(t > u for i, t in enumerate(tiles) for u in tiles[i + 1:])
    if (inversions + blank // 4) % 2 == 0:
        return -1
    md = sum(DIST[t][p] for p, t in enumerate(board) if t)
    if md == 0:
        return 0
    penalties = [conflict(board, line) for line in range(8)]
    limit = md + sum(penalties)
    # Every slide flips the parity of Manhattan distance. All of the
    # lower bounds have that same parity, so skip alternate depths.
    if limit < 38 and _tables is None:
        limit, solved = shallow(board, blank, md, penalties, limit)
        if solved:
            return limit
    return hard(board.copy(), blank, limit)


def main():
    values = list(map(int, sys.stdin.buffer.read().split()))
    for i in range(0, len(values) - 15, 16):
        print(solve(values[i:i + 16]))


if __name__ == "__main__":
    main()
