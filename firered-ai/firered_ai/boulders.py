"""Strength boulder puzzles: push a boulder onto a floor switch (Victory Road).

A breadth-first search over (where the player stands, where the boulder is), one boulder at
a time with the others in the way. The player walks the map as the world map says (ledges
included, warps left out so a plan never leaves the map); a boulder moves one tile onto
floor that nothing stands on.
"""

from __future__ import annotations

from collections import deque

from .world import DIRS, WALL, WATER

LIMIT = 400_000  # states looked at before giving up


def boulder_floor(m, x: int, y: int) -> bool:
    if (x, y) in m.holes:
        return True  # it drops through
    c = m.cell(x, y)
    return c is not None and not c & (WALL | WATER) and (x, y) not in m.warp_at


def solve(world, here: str, player: tuple[int, int], boulders: list[tuple[int, int]],
          switches: set[tuple[int, int]] = frozenset(), people: set[tuple[int, int]] = frozenset(),
          limit: int = LIMIT, reach: set[tuple[int, int]] = frozenset(),
          only: set[int] | None = None) -> list[tuple[str, tuple]] | None:
    """Presses that put a boulder on a switch, or (with `reach`) get the player to one of those
    tiles, moving one boulder: [(direction, (player x, y, boulder x, y) after)]. None if
    there's no way (in `limit` states). `only`: which boulders (by index) may be the one moved."""
    m = world.maps[here]
    best = None
    for i, b in enumerate(boulders):
        if only is not None and i not in only:
            continue
        if b in switches or tuple(player) in reach:
            return []
        others = set(boulders[:i] + boulders[i + 1:]) | set(people)
        start = (player[0], player[1], b[0], b[1])
        prev = {start: None}
        todo = deque([start])
        found = None
        while todo and len(prev) < limit:
            st = todo.popleft()
            px, py, bx, by = st
            if (bx, by) in switches or (px, py) in reach:
                found = st
                break
            for d, (dx, dy) in DIRS.items():
                nx, ny = px + dx, py + dy
                if (nx, ny) == (bx, by):
                    tx, ty = bx + dx, by + dy
                    if (tx, ty) in others or not boulder_floor(m, tx, ty) or m.height_change(bx, by, tx, ty) \
                            or m.height_change(px, py, bx, by):
                        continue
                    nxt = (nx, ny, tx, ty)
                else:
                    on = m.warp_at.get((px, py))
                    if on is not None and len(on) > 5 and on[5] == d:
                        continue  # off an arrow warp the way it points: leaves the map
                    w = m.warp_at.get((nx, ny))
                    if w is not None and len(w) > 5 and w[5] and w[5] != d:
                        c = m.cell(nx, ny)  # across an arrow warp: just floor
                        r = (here, nx, ny) if c is not None and not c & (WALL | WATER) else None
                    else:
                        r = world._step(m, px, py, d, False)
                    if r is None or r[0] != here or ((r[1], r[2]) in m.warp_at and r[1:] != (nx, ny)):
                        continue
                    if (r[1], r[2]) in m.warp_at and not (w is not None and len(w) > 5 and w[5] and w[5] != d):
                        continue
                    if (r[1], r[2]) in others or (r[1], r[2]) == (bx, by):
                        continue
                    nxt = (r[1], r[2], bx, by)
                if nxt not in prev:
                    prev[nxt] = (st, d)
                    todo.append(nxt)
        if found is None:
            continue
        path = []
        st = found
        while prev[st] is not None:
            p, d = prev[st]
            path.append((d, st))
            st = p
        path.reverse()
        if best is None or len(path) < len(best):
            best = path
    return best


def walk_to(world, here: str, start: tuple[int, int], walls: set, reach: set, limit: int = 50_000) -> bool:
    """Whether the player can walk to a `reach` tile without leaving the map or moving a boulder."""
    m = world.maps[here]
    seen = {tuple(start)}
    todo = deque([tuple(start)])
    while todo and len(seen) < limit:
        x, y = todo.popleft()
        if (x, y) in reach:
            return True
        for d in DIRS:
            r = world._step(m, x, y, d, False)
            if r is None or r[0] != here or (r[1], r[2]) in walls or (r[1], r[2]) in seen:
                continue
            if (r[1], r[2]) in m.warp_at and (r[1], r[2]) not in reach:
                continue
            seen.add((r[1], r[2]))
            todo.append((r[1], r[2]))
    return False
