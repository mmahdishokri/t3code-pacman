import math
import json
import urllib.parse
from collections import deque

CELL = 40
COLS = 28
ROWS = 21
W = COLS * CELL  # 1120
H = ROWS * CELL  # 840

wall_blocks = [
    (2, 2, 4, 2), (7, 2, 5, 2), (13, 1, 2, 3), (16, 2, 5, 2), (22, 2, 4, 2),
    (2, 5, 4, 1), (7, 5, 2, 3), (10, 5, 8, 1), (13, 6, 2, 2), (19, 5, 2, 3), (22, 5, 4, 1),
    (0, 7, 6, 2), (22, 7, 6, 2),
    (0, 10, 6, 3), (22, 10, 6, 3),
    (7, 9, 2, 4), (19, 9, 2, 4),
    (2, 14, 4, 1), (7, 14, 5, 1), (13, 13, 2, 2), (16, 14, 5, 1), (22, 14, 4, 1),
    (0, 16, 3, 1), (4, 16, 2, 1), (7, 16, 2, 1), (10, 16, 8, 1), (13, 17, 2, 2), (19, 16, 2, 1), (22, 16, 2, 1), (25, 16, 3, 1),
    (2, 18, 10, 1), (16, 18, 10, 1),
]

wall_cells = set()
for c, r, w, h in wall_blocks:
    for cc in range(c, c + w):
        for rr in range(r, r + h):
            wall_cells.add((cc, rr))
for cc in range(COLS):
    wall_cells.add((cc, 0))
    wall_cells.add((cc, ROWS - 1))
for rr in range(ROWS):
    if rr != 9:
        wall_cells.add((0, rr))
        wall_cells.add((COLS - 1, rr))

ghost_house_wall = set()
for cc in range(10, 18):
    for rr in range(9, 12):
        ghost_house_wall.add((cc, rr))

def is_open_pac(c, r):
    if not (0 <= c < COLS and 0 <= r < ROWS):
        return False
    return (c, r) not in wall_cells and (c, r) not in ghost_house_wall

def is_open_ghost(c, r, allow_house=False):
    if not (0 <= c < COLS and 0 <= r < ROWS):
        return False
    if (c, r) in wall_cells:
        return False
    if not allow_house and (c, r) in ghost_house_wall:
        return False
    if (c, r) in ghost_house_wall:
        if r == 9 and c in (13, 14):
            return True
        if r == 10 and 11 <= c <= 16:
            return True
        return False
    return True

def neighbors(c, r, allow_house=False, is_pac=False):
    res = []
    for dc, dr in [(1,0), (-1,0), (0,1), (0,-1)]:
        nc, nr = c + dc, r + dr
        # Classic Pac-Man Warp Tunnel on row 9!
        if r == 9 and dr == 0:
            if nc < 0:
                nc = COLS - 1
            elif nc >= COLS:
                nc = 0
        if is_pac:
            if is_open_pac(nc, nr):
                res.append((nc, nr))
        else:
            if is_open_ghost(nc, nr, allow_house=allow_house):
                res.append((nc, nr))
    return res

def bfs_dist(start, allow_house=False, is_pac=False):
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in neighbors(u[0], u[1], allow_house=allow_house, is_pac=is_pac):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist

def bfs_next_step(start, goal, allow_house=False, is_pac=False):
    if start == goal:
        return start
    dist = bfs_dist(goal, allow_house=allow_house, is_pac=is_pac)
    best, best_d = start, 10**9
    for v in neighbors(start[0], start[1], allow_house=allow_house, is_pac=is_pac):
        d = dist.get(v, 10**9)
        if d < best_d:
            best_d, best = d, v
    return best

DT = 0.30
TICKS = 600
DURATION = TICKS * DT  # 180.0s (3 full minutes!)

power_pellets_init = {(1, 3), (26, 3), (1, 15), (26, 15)}
no_pellet_cells = {(14, 15), (13, 12), (14, 12), (0, 9), (27, 9)}

pellets = set()
for r in range(1, ROWS - 1):
    for c in range(1, COLS - 1):
        if (c, r) in wall_cells or (c, r) in ghost_house_wall or (c, r) in power_pellets_init or (c, r) in no_pellet_cells:
            continue
        if 9 <= c <= 18 and 8 <= r <= 12:
            continue
        pellets.add((c, r))

all_open = [(c, r) for r in range(ROWS) for c in range(COLS) if is_open_pac(c, r)]
dist_cache = {cell: bfs_dist(cell, allow_house=False, is_pac=True) for cell in all_open}

def get_dist(a, b):
    return dist_cache.get(a, {}).get(b, 999)

pac = (14, 15)
pac_prev = (15, 15)
remaining_pellets = set(pellets)
remaining_powers = set(power_pellets_init)

ghosts = [
    {"name": "blinky", "color": "#ff2e4c", "pos": (13, 8),  "prev": (14, 8),  "state": "normal", "timer": 0, "scatter": (26, 1),  "home": (13, 10)},
    {"name": "pinky",  "color": "#ffb8ff", "pos": (14, 8),  "prev": (13, 8),  "state": "normal", "timer": 0, "scatter": (1, 1),   "home": (14, 10)},
    {"name": "inky",   "color": "#00e5ff", "pos": (21, 13), "prev": (21, 14), "state": "normal", "timer": 0, "scatter": (26, 19), "home": (12, 10)},
    {"name": "clyde",  "color": "#ffb851", "pos": (6, 13),  "prev": (6, 14),  "state": "normal", "timer": 0, "scatter": (1, 19),  "home": (15, 10)},
]

fright_ticks = 0
combo_count = 0

pac_history = []
# Separate motion samples list (supports smooth half-ticks for eyes & 2-tick smooth glides for frightened ghosts!)
ghost_motion = {g["name"]: [(0.0, g["pos"][0], g["pos"][1])] for g in ghosts}
ghost_state_events = {g["name"]: [] for g in ghosts}
pellet_eat_tick = {}
power_eat_tick = {}
score_popups = []

cherry_spawn = 80
cherry_eaten = None
straw_spawn = 220
straw_eaten = None
orange_spawn = 380
orange_eaten = None
apple_spawn = 510
apple_eaten = None

for tick in range(TICKS + 1):
    pac_history.append((tick, pac[0], pac[1]))
    for g in ghosts:
        ghost_state_events[g["name"]].append((tick, g["state"], fright_ticks))

    if tick == TICKS:
        break

    pac_nbs = neighbors(pac[0], pac[1], is_pac=True)

    def score_pac_move(nc):
        min_h_dist = min((get_dist(nc, g["pos"]) for g in ghosts if g["state"] == "normal"), default=99)
        score = 0.0
        if min_h_dist == 0:
            return -1e9
        if min_h_dist == 1:
            score -= 6000.0
        elif min_h_dist == 2:
            score -= 800.0
        elif min_h_dist == 3:
            score -= 160.0

        fright_ghosts = [g for g in ghosts if g["state"] == "fright"]
        if fright_ghosts and fright_ticks > 4:
            nearest_fg = min(fright_ghosts, key=lambda g: get_dist(nc, g["pos"]))
            score -= get_dist(nc, nearest_fg["pos"]) * 38.0
        else:
            if cherry_spawn <= tick and cherry_eaten is None and tick < cherry_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif straw_spawn <= tick and straw_eaten is None and tick < straw_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif orange_spawn <= tick and orange_eaten is None and tick < orange_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif apple_spawn <= tick and apple_eaten is None and tick < apple_spawn + 55:
                score -= get_dist(nc, (14, 12)) * 22.0
            elif remaining_powers and (
                tick in range(25, 65)
                or tick in range(155, 200)
                or tick in range(305, 355)
                or tick in range(445, 495)
            ):
                nearest_p = min(remaining_powers, key=lambda p: get_dist(nc, p))
                score -= get_dist(nc, nearest_p) * 28.0
            elif remaining_pellets:
                nearest_dot = min(remaining_pellets, key=lambda p: get_dist(nc, p))
                score -= get_dist(nc, nearest_dot) * 18.0
                if nc in remaining_pellets:
                    score += 35.0
            else:
                # Board cleared! Patrol corners & dodge ghosts
                patrol = [(1, 1), (26, 1), (26, 19), (1, 19)][(tick // 40) % 4]
                score -= get_dist(nc, patrol) * 12.0

        if nc == pac_prev and min_h_dist > 2:
            score -= 14.0
        return score

    old_pac = pac
    next_pac = max(pac_nbs, key=score_pac_move)
    pac_prev = pac
    pac = next_pac

    if pac in remaining_pellets:
        remaining_pellets.remove(pac)
        pellet_eat_tick[pac] = tick + 1

    if pac in remaining_powers:
        remaining_powers.remove(pac)
        power_eat_tick[pac] = tick + 1
        fright_ticks = 30
        combo_count = 0
        for g in ghosts:
            if g["state"] == "normal":
                g["state"] = "fright"
                g["prev"] = g["pos"]

    if pac == (14, 12):
        if cherry_spawn <= tick and cherry_eaten is None and tick < cherry_spawn + 55:
            cherry_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "100", "#ff5e7e"))
        elif straw_spawn <= tick and straw_eaten is None and tick < straw_spawn + 55:
            straw_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "300", "#ff9e5e"))
        elif orange_spawn <= tick and orange_eaten is None and tick < orange_spawn + 55:
            orange_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "500", "#ffb851"))
        elif apple_spawn <= tick and apple_eaten is None and tick < apple_spawn + 55:
            apple_eaten = tick + 1
            score_popups.append((tick + 1, 14, 12, "700", "#ff4d6d"))

    for g in ghosts:
        if g["state"] == "fright" and (g["pos"] == pac or g["pos"] == old_pac):
            g["state"] = "eyes"
            combo_count += 1
            pts = 200 * (2 ** (combo_count - 1))
            score_popups.append((tick + 1, pac[0], pac[1], str(pts), "#00e5ff"))

    for g in ghosts:
        if g["state"] == "fright" and (tick % 2 == 1):
            # Smooth half-speed glide: do NOT record a duplicate pause point;
            # the next even-tick arrival will interpolate smoothly over 2 ticks!
            continue

        steps = 2 if g["state"] == "eyes" else 1
        step_positions = []
        for step_idx in range(steps):
            gpos = g["pos"]
            gprev = g["prev"]

            if g["state"] == "house":
                g["timer"] -= 1
                if g["timer"] <= 0:
                    nxt = bfs_next_step(gpos, (13, 8), allow_house=True)
                    g["prev"] = gpos
                    g["pos"] = nxt
                    step_positions.append((tick + 1.0, nxt))
                    if nxt == (13, 8):
                        g["state"] = "normal"
                else:
                    step_positions.append((tick + 1.0, gpos))
                break

            elif g["state"] == "eyes":
                nxt = bfs_next_step(gpos, g["home"], allow_house=True)
                g["prev"] = gpos
                g["pos"] = nxt
                t_arr = tick + (0.5 if step_idx == 0 else 1.0)
                step_positions.append((t_arr, nxt))
                if nxt == g["home"]:
                    g["state"] = "house"
                    g["timer"] = 6
                    break

            elif g["state"] == "fright":
                nbs = neighbors(gpos[0], gpos[1], allow_house=False)
                valid = [v for v in nbs if v != gprev] or nbs
                nxt = max(valid, key=lambda v: get_dist(v, pac) + (0.2 if v == g["scatter"] else 0))
                g["prev"] = gpos
                g["pos"] = nxt
                step_positions.append((tick + 1.0, nxt))
                if nxt == pac or (nxt == old_pac and gpos == pac):
                    g["state"] = "eyes"
                    combo_count += 1
                    pts = 200 * (2 ** (combo_count - 1))
                    score_popups.append((tick + 1, pac[0], pac[1], str(pts), "#00e5ff"))
                    break

            else:
                in_scatter = ((tick // 36) % 4 == 0)
                if in_scatter:
                    target = g["scatter"]
                else:
                    if g["name"] == "blinky":
                        target = pac
                    elif g["name"] == "pinky":
                        dc, dr = pac[0] - pac_prev[0], pac[1] - pac_prev[1]
                        tc = max(1, min(COLS-2, pac[0] + dc*4))
                        tr = max(1, min(ROWS-2, pac[1] + dr*4))
                        target = min(all_open, key=lambda p: abs(p[0]-tc)+abs(p[1]-tr))
                    elif g["name"] == "inky":
                        tx, ty = 27 - pac[0], 20 - pac[1]
                        target = min(all_open, key=lambda p: abs(p[0]-tx)+abs(p[1]-ty))
                    else:
                        target = pac if get_dist(gpos, pac) > 7 else g["scatter"]

                nbs = neighbors(gpos[0], gpos[1], allow_house=False)
                safe_nbs = [v for v in nbs if v != pac and not (v == old_pac and gpos == pac)]
                if not safe_nbs:
                    safe_nbs = [gpos]
                non_rev = [v for v in safe_nbs if v != gprev]
                choices = non_rev if non_rev else safe_nbs
                nxt = min(choices, key=lambda v: get_dist(v, target))
                g["prev"] = gpos
                g["pos"] = nxt
                step_positions.append((tick + 1.0, nxt))

        for t_arr, pos_arr in step_positions:
            ghost_motion[g["name"]].append((t_arr, pos_arr[0], pos_arr[1]))

    if fright_ticks > 0:
        fright_ticks -= 1
        if fright_ticks == 0:
            for g in ghosts:
                if g["state"] == "fright":
                    g["state"] = "normal"

# Ensure every ghost motion list ends cleanly at TICKS
for g in ghosts:
    gm = ghost_motion[g["name"]]
    if gm[-1][0] < TICKS:
        gm.append((float(TICKS), gm[-1][1], gm[-1][2]))

# Helper: sample ghost grid pos at integer tick for strict collision check
def sample_pos_at_tick(motion_list, t):
    # Find latest entry with time <= t
    pos = (motion_list[0][1], motion_list[0][2])
    for mt, mc, mr in motion_list:
        if mt <= t + 1e-6:
            pos = (mc, mr)
        else:
            break
    return pos

# STRICT ASSERTIONS: ZERO hostile collisions AND ZERO mid-tick edge swaps!
hostile_same = 0
hostile_swap = 0
for t in range(TICKS):
    p0 = (pac_history[t][1], pac_history[t][2])
    p1 = (pac_history[t+1][1], pac_history[t+1][2])
    for g in ghosts:
        gm = ghost_motion[g["name"]]
        gs = ghost_state_events[g["name"]]
        g0, st0 = sample_pos_at_tick(gm, t), gs[t][1]
        g1, st1 = sample_pos_at_tick(gm, t + 1), gs[t+1][1]
        if st0 == "normal" and g0 == p0:
            hostile_same += 1
        if st0 == "normal" and st1 == "normal" and g0 == p1 and g1 == p0:
            hostile_swap += 1

assert hostile_same == 0 and hostile_swap == 0, f"Collision detected! same={hostile_same} swap={hostile_swap}"
print(f"VERIFIED: 0 hostile collisions, 0 mid-tick swaps across all {TICKS} ticks ({DURATION}s)!")

# --- Build Compressed SVG (budget edition) ---
# Size-optimised renderer. The look and the timeline match the original renderer;
# the savings come from:
#  * all pellets drawn as ONE dashed path (zero-length dashes + round caps = dots);
#  * the "eaten" effect is ONE mask: Pac-Man's own route stroked in black and
#    revealed with stroke-dashoffset in lock-step with his motion (Pac-Man moves
#    exactly 1 cell per tick, so the reveal is linear except at warp-tunnel jumps);
#  * Pac-Man's animateMotion re-uses that same route path through <mpath>;
#  * dynamic layers drawn in cell units (transform=matrix(40 0 0 40 20 20));
#  * ghost body/eyes/frightened face defined once in <defs> and <use>d; the
#    frightened white flash is one shared animation;
#  * compact number formatting and minimal URL-encoding.
DUR = f"{DURATION:.0f}s"
REP = f"dur='{DUR}' repeatCount='indefinite'"


def cx(col): return col * CELL + CELL // 2
def cy(row): return row * CELL + CELL // 2


def num(v, nd=4):
    s = f"{v:.{nd}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    if s.startswith("0."):
        s = s[1:]
    if s in ("", "0"):
        return "0"
    return ("-" if neg else "") + s


def nums(vals, nd=4):
    out, prev = "", ""
    for v in vals:
        t = num(v, nd)
        if out and not (t[0] == "-" or (t[0] == "." and "." in prev)):
            out += " "
        out += t
        prev = t
    return out


def kt_str(vals, nd=4):
    return ";".join(num(v, nd) for v in vals)


def simplify(pts):
    """Drop interior points that continue in the same direction (keeps reversals)."""
    out = [pts[0]]
    for p in pts[1:]:
        if p == out[-1]:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            d1 = (b[0] - a[0], b[1] - a[1])
            d2 = (p[0] - b[0], p[1] - b[1])
            cross = d1[0] * d2[1] - d1[1] * d2[0]
            dot = d1[0] * d2[0] + d1[1] * d2[1]
            if abs(cross) < 1e-9 and dot > 0:
                out[-1] = p
                continue
        out.append(p)
    return out


def poly_d(pts, nd=3):
    pts = simplify(pts)
    d = "M" + nums(pts[0], nd)
    x0, y0 = pts[0]
    for x1, y1 in pts[1:]:
        if abs(y1 - y0) < 1e-9:
            c = ["H" + num(x1, nd), "h" + num(x1 - x0, nd)]
        elif abs(x1 - x0) < 1e-9:
            c = ["V" + num(y1, nd), "v" + num(y1 - y0, nd)]
        else:
            raise AssertionError(f"Diagonal jump detected: {(x0, y0)} -> {(x1, y1)}")
        d += min(c, key=len)
        x0, y0 = x1, y1
    return d


def expand_warps(samples):
    """Same warp-tunnel handling as the original compress_motion: off-edge exit,
    hidden jump, off-edge entry. Returns (kept points, warp intervals)."""
    expanded = [samples[0]]
    warp_intervals = []
    for i in range(1, len(samples)):
        t0, c0, r0 = expanded[-1]
        t1, c1, r1 = samples[i]
        if r0 == 9 and r1 == 9 and abs(c1 - c0) > 20:
            dt = t1 - t0
            exit_c = -0.6 if c0 == 0 else COLS - 0.4
            enter_c = COLS - 0.4 if c1 == COLS - 1 else -0.6
            t_out = t0 + dt * 0.48
            t_in = t0 + dt * 0.52
            expanded.append((t_out, exit_c, 9))
            expanded.append((t_in, enter_c, 9))
            warp_intervals.append((t_out / TICKS, t_in / TICKS))
        expanded.append((t1, c1, r1))

    kept = [expanded[0]]
    for i in range(1, len(expanded) - 1):
        t0, c0, r0 = kept[-1]
        t1, c1, r1 = expanded[i]
        t2, c2, r2 = expanded[i + 1]
        dt1, dt2 = t1 - t0, t2 - t1
        if dt1 <= 0 or dt2 <= 0:
            continue
        if c1 < 0 or c1 > COLS - 1 or abs(c1 - c0) > 20 or abs(c2 - c1) > 20:
            kept.append(expanded[i])
            continue
        vx1, vy1 = (c1 - c0) / dt1, (r1 - r0) / dt1
        vx2, vy2 = (c2 - c1) / dt2, (r2 - r1) / dt2
        if abs(vx1 - vx2) > 1e-6 or abs(vy1 - vy2) > 1e-6:
            kept.append(expanded[i])
    kept.append(expanded[-1])
    return kept, warp_intervals


def speed_breaks(ts, ss):
    """Indices where the scalar speed ds/dt changes (plus first/last)."""
    keep = [0]
    for i in range(1, len(ts) - 1):
        v1 = (ss[i] - ss[i - 1]) / (ts[i] - ts[i - 1])
        v2 = (ss[i + 1] - ss[i]) / (ts[i + 1] - ts[i])
        if abs(v1 - v2) > 1e-9:
            keep.append(i)
    keep.append(len(ts) - 1)
    return keep


def ghost_motion_attrs(samples):
    """Shortest of: path + sparse keyPoints (only at speed changes) or values list."""
    kept, warps = expand_warps(samples)
    ts = [t for t, _, _ in kept]
    pts = [(c, r) for _, c, r in kept]
    ss = [0.0]
    for i in range(1, len(pts)):
        ss.append(ss[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = ss[-1]
    idx = speed_breaks(ts, ss)
    a_path = (f"path='{poly_d(pts)}' keyPoints='{kt_str([ss[i] / total for i in idx], 5)}' "
              f"keyTimes='{kt_str([ts[i] / TICKS for i in idx])}'")
    a_vals = (f"values='{';'.join(nums(p, 3) for p in pts)}' "
              f"keyTimes='{kt_str([t / TICKS for t in ts])}'")
    return min(a_path, a_vals, key=len), warps


def discrete_events(per_tick, extra=()):
    """per_tick: value at each tick 0..TICKS. extra: (t0, t1, value) overrides
    (warp hiding). Returns compressed (values, keyTimes) for calcMode=discrete."""
    ev = [(t / TICKS, v) for t, v in enumerate(per_tick)]
    for a, b, v in extra:
        before = [e for e in ev if e[0] <= a][-1][1]
        after_val = [e for e in ev if e[0] <= b][-1][1]
        ev = [e for e in ev if not (a <= e[0] <= b)]
        ev += [(a, v), (b, after_val)]
        ev.sort()
    out = [ev[0]]
    for t, v in ev[1:]:
        if v != out[-1][1]:
            out.append((t, v))
    return ";".join(v for _, v in out), kt_str([t for t, _ in out])


# ---- Pac-Man route (shared by his animateMotion and the pellet "eaten" mask) ----
# Warp jumps are replaced by a detour drawn outside the board (row -1), so the
# route stays one continuous subpath (dash patterns restart per subpath).
pac_route = [(pac_history[0][1], pac_history[0][2])]
pac_breaks = [(0.0, 0.0)]  # (tick, distance along route)
pac_hide = []
_s = 0.0
for t in range(TICKS):
    a = (pac_history[t][1], pac_history[t][2])
    b = (pac_history[t + 1][1], pac_history[t + 1][2])
    if abs(b[0] - a[0]) > 20:
        assert a[1] == b[1] == 9
        if a[0] == 0:
            det = [(-1, 9), (-1, -1), (COLS, -1), (COLS, 9), (COLS - 1, 9)]
        else:
            det = [(COLS, 9), (COLS, -1), (-1, -1), (-1, 9), (0, 9)]
        seg = [a] + det
        L = sum(abs(seg[i + 1][0] - seg[i][0]) + abs(seg[i + 1][1] - seg[i][1]) for i in range(len(seg) - 1))
        pac_breaks += [(t, _s), (t + 0.48, _s + 0.6), (t + 0.52, _s + L - 0.6), (t + 1, _s + L)]
        pac_hide.append(((t + 0.48) / TICKS, (t + 0.52) / TICKS))
        pac_route += det
        _s += L
    else:
        assert abs(b[0] - a[0]) + abs(b[1] - a[1]) == 1, "Pac-Man must move exactly one cell per tick"
        pac_route.append(b)
        _s += 1
pac_breaks.append((float(TICKS), _s))
ROUTE_LEN = _s
_bi = speed_breaks([t for t, _ in pac_breaks], [s for _, s in pac_breaks])
pac_breaks = [pac_breaks[i] for i in _bi]


def route_s(t):
    for (t0, s0), (t1, s1) in zip(pac_breaks, pac_breaks[1:]):
        if t0 <= t <= t1:
            return s0 + (s1 - s0) * (t - t0) / (t1 - t0)
    raise ValueError(t)


ROUTE_D = poly_d(pac_route)
LAST_EAT = max(pellet_eat_tick.values())
PELLET_RESET = 0.995  # same moment the original per-pellet animations reset
assert LAST_EAT / TICKS < PELLET_RESET
# Mask reveal: exact up to the last eaten pellet, then sweep (over already-empty
# cells) to fully revealed, reset to "nothing revealed" at .995 like the original.
_mk = [(t, s) for t, s in pac_breaks if t < LAST_EAT] + [(LAST_EAT, route_s(LAST_EAT))]
mask_kt = [t / TICKS for t, _ in _mk] + [PELLET_RESET, PELLET_RESET, 1]
mask_v = [ROUTE_LEN - s for _, s in _mk] + [0, ROUTE_LEN, ROUTE_LEN]
mask_anim = (f"<animate attributeName='stroke-dashoffset' values='{';'.join(num(v, 3) for v in mask_v)}' "
             f"keyTimes='{kt_str(mask_kt, 6)}' {REP}/>")
pac_motion_attrs = (f"keyPoints='{kt_str([s / ROUTE_LEN for _, s in pac_breaks], 6)}' "
                    f"keyTimes='{kt_str([t / TICKS for t, _ in pac_breaks], 6)}'")


def pellet_path_d():
    """Horizontal runs as 'M c r h n' (rendered with dasharray '0 1', offset .5 and
    the path shifted by -.5 => one round dot per cell centre); leftover singles
    are merged into vertical runs."""
    rows = {}
    for c, r in pellets:
        rows.setdefault(r, []).append(c)
    runs_h, singles = [], set()
    for r in sorted(rows):
        cs = sorted(rows[r])
        start = prev = cs[0]
        for c in cs[1:] + [None]:
            if c is not None and c == prev + 1:
                prev = c
                continue
            if prev > start:
                runs_h.append((start, r, prev - start + 1))
            else:
                singles.add((start, r))
            if c is not None:
                start = prev = c
    runs_v = []
    for c, r in sorted(singles):
        if (c, r - 1) in singles:
            continue
        n = 1
        while (c, r + n) in singles:
            n += 1
        runs_v.append((c, r, n))
    subs = [((c, r), "h", n) for c, r, n in runs_h]
    # vertical subpaths live at x=c+.5 (path is shifted by -.5), start half a cell up
    subs += [((c + 0.5, r - 0.5), "v", n) for c, r, n in runs_v]
    d, pen = "", None
    for (x, y), cmd, n in subs:
        if pen is None:
            d += "M" + nums((x, y), 2)
        else:
            d += min("M" + nums((x, y), 2), "m" + nums((x - pen[0], y - pen[1]), 2), key=len)
        d += cmd + num(n)
        pen = (x + n, y) if cmd == "h" else (x, y + n)
    return d


def render_board_svg(bright=False):
    w_outer = ".88" if bright else ".28"
    w_inner = ".45" if bright else ".15"
    b_outer = ".85" if bright else ".26"
    b_inner = ".4" if bright else ".14"
    gh_outer = ".92" if bright else ".34"
    gh_inner = ".48" if bright else ".17"
    gate_op = ".95" if bright else ".55"
    pel_op = ".9" if bright else ".36"
    pow_hi = "1" if bright else ".74"
    pow_lo = ".2" if bright else ".18"
    ghost_op = ".96" if bright else ".62"
    eyes_op_val = "1" if bright else ".85"
    fright_op_val = "1" if bright else ".82"
    pac_op = "1" if bright else ".7"
    fruit_op = "1" if bright else ".74"
    pop_op = "1" if bright else ".86"
    CELLS = "matrix(40 0 0 40 20 20)"

    s = []
    if bright:
        s.append(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H+64}' width='{W}' height='{H+64}'>")
        s.append(f"<rect width='{W}' height='{H+64}' rx='18' fill='#04040a'/>")
        s.append(
            f"<text x='36' y='40' font-family='monospace' font-size='18' font-weight='bold' fill='#ffda1a' letter-spacing='2'>1UP</text>"
            f"<text x='{W//2}' y='40' text-anchor='middle' font-family='monospace' font-size='18' font-weight='bold' fill='#fcfaf2' letter-spacing='3'>PAC-MAN ARCADE • T3 CODE</text>"
            f"<text x='{W-36}' y='40' text-anchor='end' font-family='monospace' font-size='18' font-weight='bold' fill='#00e5ff' letter-spacing='2'>HIGH SCORE 333360</text>"
            f"<g transform='translate(0,56)'>"
        )
    else:
        s.append(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}'>")

    # ---- defs: ghost parts, frightened flash, pellet mask (Pac-Man's route) ----
    skirt1 = "M-13 13V-2A13 13 0 0 1 13-2V13L9 9 4.5 13 0 9-4.5 13-9 9Z"
    skirt2 = "M-13 13V-2A13 13 0 0 1 13-2V13L10 10 6.5 13 2.5 9-2.5 13-6.5 9-10 13Z"
    flash = []
    for t, st, ft in ghost_state_events[ghosts[0]["name"]]:
        flash.append("#e8ecff" if (1 <= ft <= 8 and t % 2 == 0) else "#2138ff")
    fl_v, fl_t = discrete_events(flash)
    s.append(
        "<defs>"
        f"<path id='b' d='{skirt1}' transform='scale(.025)'>"
        f"<animate attributeName='d' values='{skirt1};{skirt2};{skirt1}' dur='.3s' repeatCount='indefinite'/></path>"
        f"<g id='e' transform='scale(.025)' opacity='{eyes_op_val}'>"
        "<g fill='#fff8e8'><ellipse cx='-4.5' cy='-3' rx='3.2' ry='4.2'/><ellipse cx='4.5' cy='-3' rx='3.2' ry='4.2'/></g>"
        "<g fill='#1028ff'><circle cx='-3.5' cy='-3' r='1.7'/><circle cx='5.5' cy='-3' r='1.7'/></g></g>"
        f"<g id='F'><use href='#b' fill='#2138ff' fill-opacity='{ghost_op}'>"
        f"<animate attributeName='fill' calcMode='discrete' values='{fl_v}' keyTimes='{fl_t}' {REP}/></use>"
        f"<g transform='scale(.025)' opacity='{fright_op_val}' fill='#ffd6c2'>"
        "<circle cx='-4.5' cy='-3' r='2'/><circle cx='4.5' cy='-3' r='2'/>"
        "<path d='M-8 5-5 2.5-2 5 1 2.5 4 5 7 2.5' fill='none' stroke='#ffd6c2' stroke-width='1.8' stroke-linecap='round'/></g></g>"
        "<mask id='m'><rect x='-1' y='-1' width='30' height='23' fill='#fff'/>"
        f"<path id='r' d='{ROUTE_D}' fill='none' stroke='#000' stroke-width='.75' stroke-linejoin='round' stroke-dasharray='{num(ROUTE_LEN, 3)}'>{mask_anim}</path></mask>"
        "</defs>"
    )

    # ---- Maze walls (unchanged geometry) ----
    s.append("<g fill='none' stroke-linejoin='round' stroke-linecap='round'>")
    s.append(
        f"<path d='M8 354V20Q8 8 20 8H1100Q1112 8 1112 20V354M8 406V820Q8 832 20 832H1100Q1112 832 1112 820V406' stroke='#2b55ff' stroke-width='4' stroke-opacity='{w_outer}'/>"
        f"<path d='M16 354V24Q16 16 24 16H1096Q1104 16 1104 24V354M16 406V816Q16 824 24 824H1096Q1104 824 1104 816V406' stroke='#6690ff' stroke-width='1.5' stroke-opacity='{w_inner}'/>"
    )
    outer_r, inner_r = [], []
    for c, r, w, h in wall_blocks:
        x, y, bw, bh = c*CELL+6, r*CELL+6, w*CELL-12, h*CELL-12
        outer_r.append(f"<rect x='{x}' y='{y}' width='{bw}' height='{bh}' rx='10'/>")
        inner_r.append(f"<rect x='{x+5}' y='{y+5}' width='{bw-10}' height='{bh-10}' rx='6'/>")
    s.append(f"<g stroke='#2b55ff' stroke-width='3' stroke-opacity='{b_outer}'>{''.join(outer_r)}</g>")
    s.append(f"<g stroke='#6690ff' stroke-width='1.2' stroke-opacity='{b_inner}'>{''.join(inner_r)}</g>")
    gx, gy, gw, gh = 10*CELL+6, 9*CELL+6, 8*CELL-12, 3*CELL-12
    s.append(
        f"<rect x='{gx}' y='{gy}' width='{gw}' height='{gh}' rx='10' stroke='#2b55ff' stroke-width='3.2' stroke-opacity='{gh_outer}'/>"
        f"<rect x='{gx+6}' y='{gy+6}' width='{gw-12}' height='{gh-12}' rx='6' stroke='#6690ff' stroke-width='1.2' stroke-opacity='{gh_inner}'/>"
        f"<path d='M{13*CELL} {gy}h{2*CELL}' stroke='#ffb8de' stroke-width='5' stroke-opacity='{gate_op}'/>"
    )
    s.append("</g>")

    # ---- Pellets: one dashed path, eaten via the route mask ----
    s.append(
        f"<g transform='{CELLS}' mask='url(#m)'>"
        f"<path transform='translate(-.5)' d='{pellet_path_d()}' stroke='#ffb851' stroke-opacity='{pel_op}' "
        f"stroke-width='.165' stroke-linecap='round' stroke-dasharray='0 1' stroke-dashoffset='.5'/></g>"
    )

    # ---- 4 flashing power pellets (shared blink, individual "eaten") ----
    s.append(f"<g fill='#ffda1a'><animate attributeName='fill-opacity' values='{pow_hi};{pow_lo};{pow_hi}' dur='.5s' repeatCount='indefinite'/>")
    for c, r in sorted(power_pellets_init):
        if (c, r) in power_eat_tick:
            ft = power_eat_tick[(c, r)] / TICKS
            s.append(f"<circle cx='{cx(c)}' cy='{cy(r)}' r='8.5'><animate attributeName='opacity' calcMode='discrete' values='1;0;1' keyTimes='0;{num(ft)};.992' {REP}/></circle>")
        else:
            s.append(f"<circle cx='{cx(c)}' cy='{cy(r)}' r='8.5'/>")
    s.append("</g>")

    # ---- Bonus fruits ----
    def fruit(spawn, eaten, body):
        return (f"<g opacity='0'>{body}<animate attributeName='opacity' calcMode='discrete' values='0;1;0' "
                f"keyTimes='0;{num(spawn / TICKS)};{num(eaten / TICKS)}' {REP}/></g>")
    fr = []
    if cherry_eaten:
        fr.append(fruit(cherry_spawn, cherry_eaten,
            f"<path d='M-5 4Q-2-8 6-11M6 5Q7-5 6-11' fill='none' stroke='#7cff6b' stroke-width='2' stroke-opacity='{fruit_op}'/>"
            f"<g fill='#ff2e4c' fill-opacity='{fruit_op}'><circle cx='-5' cy='5' r='5.5'/><circle cx='6' cy='6' r='5.5'/></g>"))
    if straw_eaten:
        fr.append(fruit(straw_spawn, straw_eaten,
            f"<path d='M0 10Q-9 4-8-4Q-7-9 0-8Q7-9 8-4Q9 4 0 10Z' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<path d='M-5-8Q0-12 5-8' fill='none' stroke='#7cff6b' stroke-width='2.5' stroke-opacity='{fruit_op}'/>"
            f"<g fill='#fff'><circle cx='-3' cy='-2' r='1'/><circle cx='3' cy='-1' r='1'/><circle cy='4' r='1'/></g>"))
    if orange_eaten:
        fr.append(fruit(orange_spawn, orange_eaten,
            f"<circle cy='2' r='8.5' fill='#ff9f1c' fill-opacity='{fruit_op}'/>"
            f"<path d='M0-6Q4-12 7-9' fill='none' stroke='#7cff6b' stroke-width='2.2' stroke-opacity='{fruit_op}'/>"))
    if apple_eaten:
        fr.append(fruit(apple_spawn, apple_eaten,
            f"<path d='M0 10Q-9 9-9 0Q-9-8-3-7Q0-5 3-7Q9-8 9 0Q9 9 0 10Z' fill='#ff2e4c' fill-opacity='{fruit_op}'/>"
            f"<path d='M0-6Q2-12 6-11' fill='none' stroke='#7cff6b' stroke-width='2.2' stroke-opacity='{fruit_op}'/>"))
    if fr:
        s.append(f"<g transform='translate({cx(14)} {cy(12)})'>{''.join(fr)}</g>")

    # ---- Score popups ----
    s.append("<g text-anchor='middle' font-family='monospace' font-size='15' font-weight='bold'>")
    for t_pop, col, row, txt, clr in score_popups:
        f0 = t_pop / TICKS
        f1 = min(0.99, (t_pop + 5) / TICKS)
        s.append(
            f"<text x='{cx(col)}' y='{cy(row)+5}' fill='{clr}' opacity='0'>{txt}"
            f"<animate attributeName='opacity' calcMode='discrete' values='0;{pop_op};0' keyTimes='0;{num(f0)};{num(f1)}' {REP}/></text>"
        )
    s.append("</g>")

    # ---- Entities (cell units) ----
    s.append(f"<g transform='{CELLS}'><animate attributeName='opacity' values='1;1;0;1' keyTimes='0;.985;.994;1' {REP}/>")
    for g in ghosts:
        motion, g_warps = ghost_motion_attrs(ghost_motion[g["name"]])
        gs = ghost_state_events[g["name"]]
        # Three static <use>s toggled by discrete opacity timelines
        # (normal body / eyes / frightened body+face). NOTE: animating a <use>
        # href instead would be smaller, but crashes Chromium when the referenced
        # tree contains the animated skirt 'd'.
        body_v, body_t = discrete_events(["1" if st not in ("eyes", "fright") else "0" for _, st, _ in gs])
        eyes_v, eyes_t = discrete_events(["0" if st == "fright" else "1" for _, st, _ in gs])
        fr_v, fr_t = discrete_events(["1" if st == "fright" else "0" for _, st, _ in gs])
        warp = ""
        if g_warps:
            vals, kts = ["1"], [0.0]
            for a, b in g_warps:
                vals += ["0", "1"]
                kts += [a, b]
            warp = f"<animate attributeName='opacity' calcMode='discrete' values='{';'.join(vals)}' keyTimes='{kt_str(kts)}' {REP}/>"
        s.append(
            f"<g>{warp}"
            f"<use href='#b' fill='{g['color']}' fill-opacity='{ghost_op}'><animate attributeName='opacity' calcMode='discrete' values='{body_v}' keyTimes='{body_t}' {REP}/></use>"
            f"<use href='#e'><animate attributeName='opacity' calcMode='discrete' values='{eyes_v}' keyTimes='{eyes_t}' {REP}/></use>"
            f"<use href='#F' opacity='0'><animate attributeName='opacity' calcMode='discrete' values='{fr_v}' keyTimes='{fr_t}' {REP}/></use>"
            f"<animateMotion {REP} calcMode='linear' {motion}/></g>"
        )

    m_open = "M0 0 12-8.5A14.5 14.5 0 1 0 12 8.5Z"
    m_mid = "M0 0 14-3.5A14.5 14.5 0 1 0 14 3.5Z"
    m_shut = "M0 0 14.5-.4A14.5 14.5 0 1 0 14.5.4Z"
    hide = ""
    if pac_hide:
        vals, kts = ["1"], [0.0]
        for a, b in pac_hide:
            vals += ["0", "1"]
            kts += [a, b]
        hide = f"<animate attributeName='opacity' calcMode='discrete' values='{';'.join(vals)}' keyTimes='{kt_str(kts)}' {REP}/>"
    s.append(
        f"<g>{hide}<path transform='scale(.025)' d='{m_open}' fill='#ffda1a' fill-opacity='{pac_op}'>"
        f"<animate attributeName='d' values='{m_open};{m_mid};{m_shut};{m_mid};{m_open}' dur='.24s' repeatCount='indefinite'/></path>"
        f"<animateMotion {REP} rotate='auto' calcMode='linear' {pac_motion_attrs}><mpath href='#r'/></animateMotion></g>"
    )
    s.append("</g>")
    if bright:
        s.append("</g>")
    s.append("</svg>")
    return "".join(s)


def _min_encode(svg):
    """Percent-encode only what a quoted CSS url("data:...") needs."""
    for a, b in (("%", "%25"), ("#", "%23"), ("<", "%3C"), (">", "%3E"), ('"', "%22")):
        svg = svg.replace(a, b)
    return svg


board_svg = render_board_svg(bright=False)
banner_svg = render_board_svg(bright=True)
board_uri = _min_encode(board_svg)

# Mini Pac-Man cursor SVG for active/hovered sidebar menu item!
pac_cursor_svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' width='14' height='14'><path d='M8,8L14,3.5A7,7 0 1,0 14,12.5Z' fill='#ffda1a'/></svg>"
pac_cursor_uri = urllib.parse.quote(pac_cursor_svg, safe=":/,;=()'-")


def _minify_css(raw_css: str) -> str:
    import re
    out = re.sub(r"/\*.*?\*/", "", raw_css, flags=re.S)
    out = re.sub(r"\s+", " ", out)
    # Preserve descendant spaces before pseudo-classes (:not) and pseudo-elements (::-webkit-scrollbar)
    out = re.sub(r"\s*([{};,>+~])\s*", r"\1", out)
    out = re.sub(r":\s+", ":", out)
    out = re.sub(r"\b0\.(\d+)", r".\1", out)
    out = out.replace(" !important", "!important")
    return out.replace(";}", "}").strip()


raw_css = f"""@keyframes pacman-crt-glow {{
  0%, 100% {{
    box-shadow:
      inset 0 0 0 1px rgba(92, 136, 255, 0.36),
      0 6px 24px rgba(0, 0, 0, 0.55),
      0 0 16px rgba(41, 82, 255, 0.28);
  }}
  50% {{
    box-shadow:
      inset 0 0 0 1px rgba(255, 218, 26, 0.34),
      0 6px 26px rgba(0, 0, 0, 0.58),
      0 0 20px rgba(47, 91, 255, 0.36);
  }}
}}

@keyframes pacman-score-pop {{
  0% {{ opacity: 0; transform: translateY(4px) scale(0.85); }}
  25% {{ opacity: 1; transform: translateY(-4px) scale(1.04); }}
  100% {{ opacity: 0; transform: translateY(-14px) scale(1); }}
}}

@keyframes pacman-pellet-march {{
  from {{ background-position: 0 50%; }}
  to {{ background-position: -24px 50%; }}
}}

/* Balanced 180s Pac-Man Arcade Gameplay Backdrop + Subtle CRT Veil */
.dark [data-workspace-area="conversation"] {{
  background-color: #05060d !important;
  background-image:
    linear-gradient(
      180deg,
      rgba(5, 6, 13, 0.24) 0%,
      rgba(5, 6, 13, 0.14) 48%,
      rgba(5, 6, 13, 0.24) 100%
    ),
    repeating-linear-gradient(
      0deg,
      rgba(255, 236, 185, 0.013) 0px,
      rgba(255, 236, 185, 0.013) 1px,
      transparent 1px,
      transparent 3px
    ),
    radial-gradient(
      ellipse 86% 68% at 50% 45%,
      transparent 42%,
      rgba(4, 5, 11, 0.30) 100%
    ),
    url("data:image/svg+xml,@@BOARD_URI@@") !important;
  background-repeat: no-repeat, repeat, no-repeat, no-repeat !important;
  background-position: 0 0, 0 0, center center, center center !important;
  background-size: 100% 100%, auto, 100% 100%, contain !important;
  animation: none !important;
}}

/* Refined Electric-Blue Pac-Man CRT Sidebar */
.dark [data-slot="sidebar-inner"] {{
  background-color: #05060d !important;
  background-image:
    repeating-linear-gradient(
      0deg,
      rgba(255, 232, 168, 0.014) 0px,
      rgba(255, 232, 168, 0.014) 1px,
      transparent 1px,
      transparent 3px
    ),
    linear-gradient(
      180deg,
      rgba(44, 82, 212, 0.12) 0%,
      rgba(5, 6, 13, 0) 18%,
      rgba(5, 6, 13, 0) 82%,
      rgba(44, 82, 212, 0.10) 100%
    ) !important;
  background-repeat: repeat, no-repeat !important;
  background-position: 0 0, 0 0 !important;
  background-size: auto, 100% 100% !important;
  border-right: 1.5px solid rgba(56, 100, 232, 0.56) !important;
  box-shadow:
    inset -1px 0 0 rgba(102, 144, 255, 0.16),
    inset 0 1px 0 rgba(255, 218, 26, 0.12),
    2px 0 16px rgba(20, 42, 140, 0.24) !important;
}}

/* Pac-Man Menu Thread Rows */
.dark [data-thread-item] {{
  position: relative !important;
  border: 1px solid rgba(56, 98, 224, 0.22) !important;
  background: rgba(9, 12, 26, 0.84) !important;
  border-radius: 10px !important;
  margin-bottom: 4px !important;
  padding-left: 22px !important;
  transition: background-color 140ms ease, border-color 140ms ease, box-shadow 140ms ease !important;
}}

.dark [data-thread-item]::before {{
  content: "" !important;
  position: absolute !important;
  left: 7px !important;
  top: 50% !important;
  width: 5.5px !important;
  height: 5.5px !important;
  transform: translateY(-50%) !important;
  border-radius: 999px !important;
  background: rgba(245, 194, 118, 0.48) !important;
  transition: all 140ms ease !important;
}}

.dark [data-thread-item]:hover {{
  background: linear-gradient(90deg, rgba(44, 78, 196, 0.26) 0%, rgba(12, 16, 36, 0.90) 100%) !important;
  border-color: rgba(82, 124, 240, 0.54) !important;
  box-shadow:
    inset 0 0 0 1px rgba(120, 160, 255, 0.12),
    0 2px 10px rgba(0, 0, 0, 0.35) !important;
}}

.dark [data-thread-item]:hover::before {{
  width: 12px !important;
  height: 12px !important;
  left: 5px !important;
  border-radius: 0 !important;
  background: url("data:image/svg+xml,{pac_cursor_uri}") center / contain no-repeat !important;
}}

.dark [data-thread-item][data-active="true"],
.dark [data-thread-item][aria-current="page"],
.dark [data-thread-item][data-selected="true"] {{
  background: linear-gradient(90deg, rgba(48, 86, 212, 0.38) 0%, rgba(15, 22, 52, 0.92) 100%) !important;
  border-color: rgba(86, 130, 248, 0.72) !important;
  box-shadow:
    inset 0 0 0 1px rgba(255, 218, 26, 0.24),
    0 3px 12px rgba(32, 64, 180, 0.24) !important;
}}

.dark [data-thread-item][data-active="true"]::before,
.dark [data-thread-item][aria-current="page"]::before,
.dark [data-thread-item][data-selected="true"]::before {{
  width: 13px !important;
  height: 13px !important;
  left: 5px !important;
  border-radius: 0 !important;
  background: url("data:image/svg+xml,{pac_cursor_uri}") center / contain no-repeat !important;
  filter: drop-shadow(0 0 4px rgba(255, 218, 26, 0.65)) !important;
}}

.dark [data-slot="project-monogram"] {{
  border: 1px solid rgba(76, 118, 236, 0.50) !important;
  box-shadow: 0 0 8px rgba(41, 82, 220, 0.22), inset 0 1px 0 rgba(255, 218, 26, 0.22) !important;
}}

/* Working / Loading Pac-Man Pellet-Chomp Progress Bar */
.dark [data-sidebar-row="shelf:working"],
.dark [data-timeline-loading="true"] {{
  position: relative !important;
}}

.dark [data-sidebar-row="shelf:working"]::after,
.dark [data-timeline-loading="true"]::after {{
  content: "" !important;
  position: absolute !important;
  left: 12px !important;
  right: 12px !important;
  bottom: 2px !important;
  height: 3px !important;
  border-radius: 999px !important;
  background-image: radial-gradient(circle, rgba(255, 218, 26, 0.78) 1.4px, transparent 1.6px) !important;
  background-size: 12px 3px !important;
  animation: pacman-pellet-march 0.9s linear infinite !important;
  pointer-events: none !important;
}}

/* Chat Header */
.dark [data-chat-header] {{
  background: rgba(8, 10, 20, 0.92) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
  border-bottom: 1px solid rgba(58, 100, 226, 0.46) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 218, 26, 0.10),
    0 2px 12px rgba(0, 0, 0, 0.36) !important;
}}

/* Refined Maze-Framed Composer Card */
.dark [data-slot="composer-host"] {{
  background: rgba(9, 12, 24, 0.94) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(64, 108, 232, 0.50) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.05),
    0 8px 24px rgba(0, 0, 0, 0.46),
    0 0 12px rgba(36, 72, 212, 0.16) !important;
  transition: border-color 160ms ease, box-shadow 160ms ease !important;
}}

.dark [data-slot="composer-host"]:focus-within {{
  border-color: rgba(255, 218, 26, 0.58) !important;
  animation: pacman-crt-glow 4.2s ease-in-out infinite !important;
}}

/* User Message Bubble */
.dark [data-user-message-bubble] {{
  background: rgba(15, 23, 52, 0.92) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(74, 118, 234, 0.48) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.07),
    0 6px 20px rgba(0, 0, 0, 0.40) !important;
  color: #f6f4ec !important;
}}

/* Frosted-Glass Assistant Message Cards */
.dark [data-message-role="assistant"] {{
  background: transparent !important;
  box-shadow: none !important;
}}

.dark [data-message-role="assistant"] .chat-markdown {{
  background: rgba(9, 11, 21, 0.91) !important;
  backdrop-filter: blur(15px) !important;
  -webkit-backdrop-filter: blur(15px) !important;
  border: 1px solid rgba(72, 112, 224, 0.26) !important;
  border-radius: 14px !important;
  padding: 15px 19px !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.04),
    0 8px 26px rgba(0, 0, 0, 0.50) !important;
  color: #f3f1e9 !important;
  line-height: 1.65 !important;
}}

.dark [data-timeline-row-kind="work"] {{
  background: rgba(10, 12, 22, 0.87) !important;
  backdrop-filter: blur(12px) !important;
  -webkit-backdrop-filter: blur(12px) !important;
  border: 1px solid rgba(68, 106, 214, 0.22) !important;
  border-radius: 10px !important;
  padding: 4px 10px !important;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.36) !important;
}}

.dark .chat-markdown h1,
.dark .chat-markdown h2,
.dark .chat-markdown h3 {{
  color: #faeec4 !important;
  text-shadow: none !important;
}}

.dark .chat-markdown strong {{
  color: #faf7ee !important;
}}

.dark .chat-markdown a {{
  color: #79d8f0 !important;
  text-decoration-color: rgba(121, 216, 240, 0.4) !important;
}}

.dark .chat-markdown a:hover {{
  color: #f5ce47 !important;
  text-decoration-color: rgba(245, 206, 71, 0.72) !important;
}}

.dark .chat-markdown :not(pre) > code {{
  background: rgba(24, 34, 62, 0.86) !important;
  color: #f3cf78 !important;
  border: 1px solid rgba(98, 132, 204, 0.30) !important;
  border-radius: 5px !important;
  padding: 1px 5px !important;
}}

.dark .chat-markdown-codeblock {{
  background: rgba(8, 10, 18, 0.96) !important;
  border: 1px solid rgba(88, 120, 192, 0.32) !important;
  border-radius: 10px !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.04),
    0 4px 14px rgba(0, 0, 0, 0.38) !important;
}}

/* Popups, dialogs, menus, details cards, terminal drawer */
.dark [data-slot="dialog-popup"],
.dark [data-slot="popover-popup"],
.dark [data-slot="menu-popup"],
.dark [data-slot="tooltip-popup"],
.dark [data-thread-details-card] {{
  background: rgba(13, 15, 27, 0.96) !important;
  backdrop-filter: blur(14px) !important;
  -webkit-backdrop-filter: blur(14px) !important;
  border: 1px solid rgba(96, 128, 198, 0.34) !important;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.05),
    0 10px 30px rgba(0, 0, 0, 0.62) !important;
}}

.dark [data-thread-terminal-drawer] {{
  border-top: 1px solid rgba(88, 122, 196, 0.34) !important;
  box-shadow: 0 -4px 18px rgba(0, 0, 0, 0.42) !important;
}}

/* Interactive controls */
.dark [data-slot="input"],
.dark [data-slot="select-trigger"] {{
  border-color: rgba(92, 124, 196, 0.38) !important;
}}

.dark [data-slot="input"]:focus,
.dark [data-slot="select-trigger"]:focus-visible,
.dark [data-slot="button"]:focus-visible,
.dark [data-slot="switch"]:focus-visible {{
  outline-color: #f2cb3d !important;
  box-shadow: 0 0 0 2px rgba(242, 203, 61, 0.24) !important;
}}

.dark [data-slot="button"]:hover {{
  box-shadow: 0 0 8px rgba(92, 124, 196, 0.18) !important;
}}

/* Calm arcade scrollbars */
.dark ::-webkit-scrollbar {{
  width: 8px;
  height: 8px;
}}

.dark ::-webkit-scrollbar-thumb {{
  background: rgba(88, 118, 188, 0.40) !important;
  border-radius: 999px;
}}

.dark ::-webkit-scrollbar-thumb:hover {{
  background: rgba(242, 203, 61, 0.70) !important;
}}

.dark [data-slot="scroll-area-thumb"] {{
  background: rgba(88, 118, 188, 0.42) !important;
}}

.dark [data-slot="scroll-area-thumb"]:hover {{
  background: rgba(242, 203, 61, 0.72) !important;
}}

.dark svg.lucide {{
  stroke-width: 1.8;
}}

@media (prefers-reduced-motion: reduce) {{
  .dark [data-workspace-area="conversation"] {{
    background-image:
      repeating-linear-gradient(
        0deg,
        rgba(255, 236, 185, 0.011) 0px,
        rgba(255, 236, 185, 0.011) 1px,
        transparent 1px,
        transparent 3px
      ),
      radial-gradient(
        ellipse 80% 55% at 50% 0%,
        rgba(77, 116, 201, 0.14) 0%,
        rgba(242, 203, 61, 0.03) 45%,
        transparent 78%
      ) !important;
    background-repeat: repeat, no-repeat !important;
    background-size: auto, 100% 100% !important;
  }}

  .dark [data-slot="composer-host"]:focus-within,
  .dark [data-timeline-loading="true"]::after,
  .dark [data-sidebar-row="shelf:working"]::after {{
    animation: none !important;
  }}
}}
"""

css = _minify_css(raw_css)
assert css.count("@@BOARD_URI@@") == 1
css = css.replace("@@BOARD_URI@@", board_uri)

print(f"Board SVG: {len(board_svg)} raw -> {len(board_uri)} encoded")
print(f"Total CSS length: {len(css)} chars (limit: 100000)")
print(f"Pellets eaten: {len(pellet_eat_tick)}/{len(pellets)}, Power pellets: {len(power_eat_tick)}/4, Popups: {len(score_popups)}")
assert len(css) < 100000, f"CSS too large: {len(css)}"

from pathlib import Path

p = Path(__file__).resolve().parent.parent / "pacman.json"
banner_p = Path(__file__).resolve().parent.parent / "assets" / "pacman-live.svg"
banner_p.parent.mkdir(parents=True, exist_ok=True)
banner_p.write_text(banner_svg)
data = json.load(open(p))
data["canvas"] = "#04040a"
data["accent"] = "#2f5bff"
# Bold authentic Pac-Man CRT palette: deep obsidian black + electric arcade blue + warm phosphor text
data["colors"].update({
    "accent": "#2f5bff",
    "accentForeground": "#f8fbff",
    "accentSurface": "#101b52",
    "accentSurfaceForeground": "#c8daff",
    "border": "#2444e8",
    "canvas": "#04040a",
    "chrome": "#060711",
    "codeBackground": "#050612",
    "codeForeground": "#f6f4ec",
    "error": "#ff2e4c",
    "errorForeground": "#fff5f7",
    "errorSurface": "#2e0812",
    "focus": "#ffda1a",
    "iconMuted": "#98a8e0",
    "input": "#080a1c",
    "messageAction": "#11183d",
    "messageActionForeground": "#d8e2ff",
    "messageActionHover": "#1c2969",
    "messageForeground": "#ffffff",
    "messageSurface": "#0a102e",
    "muted": "#0a0c1f",
    "mutedForeground": "#bcc2d8",
    "placeholder": "#969ebc",
    "searchMatchActiveBackground": "#ffda1a",
    "searchMatchActiveForeground": "#05050a",
    "searchMatchBackground": "#3d3105",
    "searchMatchForeground": "#ffe75e",
    "secondary": "#0e1330",
    "secondaryForeground": "#f5f2e6",
    "secondaryLabel": "#d4d8ea",
    "sidebar": "#05050e",
    "sidebarBorder": "#2444e8",
    "sidebarControlSurface": "#0c112e",
    "sidebarForeground": "#faf8f0",
    "sidebarMutedForeground": "#b6bdd8",
    "sidebarRowActive": "#142057",
    "sidebarRowHover": "#0e153b",
    "sidebarRowSelected": "#19286e",
    "surface": "#070917",
    "surfaceOverlay": "#0b0e24",
    "surfaceRaised": "#0d1129",
    "terminalBackground": "#030308",
    "terminalCursor": "#ffda1a",
    "terminalForeground": "#faf8f0",
    "terminalScrollbar": "#2444e8",
    "terminalScrollbarHover": "#4570ff",
    "terminalSelection": "#1f39b8",
    "text": "#fcfaf2",
    "textMuted": "#c8cde0",
    "toolbar": "#060711",
    "toolbarBorder": "#2444e8",
    "toolbarControl": "#0c1233",
    "toolbarControlForeground": "#f2f5ff",
    "toolbarControlHover": "#182561",
    "toolbarForeground": "#fcfaf2",
    "update": "#00e5ff",
    "updateForeground": "#031018",
    "updateSurface": "#062533",
    "warning": "#ffda1a",
    "warningForeground": "#07070f",
    "warningSurface": "#2b2205",
})

def _minify_sections(src):
    import re
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    out, parts = [], re.split(r'("(?:[^"\\]|\\.)*")', src)
    for i, part in enumerate(parts):
        if i % 2:
            out.append(part); continue
        part = re.sub(r"\s+", " ", part)
        part = re.sub(r"\s*([{};,>])\s*", r"\1", part)
        part = re.sub(r"([{;]) *([\w-]+) *: *", r"\1\2:", part)
        out.append(part.replace(";}", "}"))
    return "".join(out).strip()

sections = _minify_sections((p.parent / "styles" / "sections.css").read_text())
css = css + "\n" + sections
print(f"UI details CSS: {len(sections)} chars; total theme CSS: {len(css)} chars (limit: 100000)")
assert len(css) <= 100000, f"Theme CSS too large: {len(css)}"
data["css"] = css
json.dump(data, open(p, "w"), indent=2)
print("Successfully wrote upgraded 180s high-contrast pacman.json!")
