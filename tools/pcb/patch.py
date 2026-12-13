"""Hand route tweaks after Freerouting (tied to this routing: each one asserts its segments exist).
Closes trapped GND pour pockets by running tracks alongside each other."""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); MM = pcbnew.FromMM; T = pcbnew.ToMM
P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
TWEAKS = [  # (net, layer, width, segments to remove, segments to add)
    # USB pair from the ESD chip to the series resistors: D- beside D+ (0.5 mm pitch, 0.25 mm gap) instead of ~3 mm apart.
    # D- leaves pad 1 over D+'s via, drops past pad 3 and runs on the inside; D+ moved 0.133 mm down to make room.
    ('/USB_D-', pcbnew.F_Cu, 0.25,
     [((111.05, 118.413), (121.678, 118.413)), ((121.678, 118.413), (124.556, 121.291)), ((124.556, 121.291), (125.46, 121.291)),
      ((125.46, 121.291), (127.4, 119.351)), ((127.4, 119.351), (127.4, 118.725))],
     [((111.05, 118.413), (113.6, 118.413)), ((113.6, 118.413), (113.6, 119.35)), ((113.6, 119.35), (115.583, 121.333)),
      ((115.583, 121.333), (125.585, 121.333)), ((125.585, 121.333), (127.4, 119.518)), ((127.4, 119.518), (127.4, 118.725))]),
    ('/USB_D+', pcbnew.F_Cu, 0.25,
     [((112.95, 119.388), (115.262, 121.7)), ((115.262, 121.7), (125.925, 121.7)), ((125.925, 121.7), (128.9, 118.725))],
     [((112.95, 119.388), (115.395, 121.833)), ((115.395, 121.833), (125.792, 121.833)), ((125.792, 121.833), (128.9, 118.725))]),
]
# GND pads the pour reaches with fewer than two thermal spokes (or only through an island): connect solid
for ref, num in (('J2', 'SH'), ('U1', '3'), ('TP8', '1'), ('C19', '2'), ('C14', '2')):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == num and p.GetNetname() == 'GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
def near(p, q): return abs(T(p.x) - q[0]) < 0.02 and abs(T(p.y) - q[1]) < 0.02
for net, layer, w, rem, add in TWEAKS:
    n = b.FindNet(net); hit = []
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK' or t.GetNetname() != net or t.GetLayer() != layer: continue
        for s, e in rem:
            if (near(t.GetStart(), s) and near(t.GetEnd(), e)) or (near(t.GetStart(), e) and near(t.GetEnd(), s)):
                hit.append(t); break
    if len(hit) != len(rem):   # tied to one routing: after a reroute, re-check it by hand
        print('tweak', net, 'SKIPPED: segments not found'); continue
    for t in hit: b.Remove(t)
    for s, e in add:
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*s)); t.SetEnd(P(*e)); t.SetLayer(layer); t.SetWidth(MM(w)); t.SetNet(n); b.Add(t)
    print('tweak', net, 'ok')

# Freerouting keeps 0.15 mm copper clearance but can leave a via's drill a hair inside the 0.2 mm hole
# clearance to a neighbouring track: nudge such vias clear and drag their own tracks' ends along.
import math
HOLE_CLR = 0.2
def segp(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L)); return ax + u * dx, ay + u * dy
nudged = 0
def obstacles(net):
    out = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetNetCode() != net:
            out.append(('s', (T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y)), T(t.GetWidth()) / 2))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() not in (net, 0):
                bb = p.GetBoundingBox(); out.append(('r', (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())), 0))
    return out
def gap(x, y, dr, obs):
    g = 9
    for k, o, hw in obs:
        if k == 's': qx, qy = segp(x, y, *o); g = min(g, math.hypot(x - qx, y - qy) - hw - dr)
        else: g = min(g, math.hypot(max(o[0] - x, 0, x - o[2]), max(o[1] - y, 0, y - o[3])) - dr)
    return g
def drag_ok(v, vx, vy, x, y):
    """The via's own tracks, their ends dragged to (x, y), keep clear of other nets' vias (hole and copper)."""
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK' or t.GetNetCode() != v.GetNetCode(): continue
        e = [(T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))]
        hit = [math.hypot(px - vx, py - vy) < 0.005 for px, py in e]
        if not any(hit): continue
        e = [(x, y) if h else q for h, q in zip(hit, e)]; hw = T(t.GetWidth()) / 2
        for o in b.GetTracks():
            if o.GetClass() != 'PCB_VIA' or o.GetNetCode() == v.GetNetCode(): continue
            ox, oy = T(o.GetPosition().x), T(o.GetPosition().y)
            qx, qy = segp(ox, oy, *e[0], *e[1]); d = math.hypot(ox - qx, oy - qy) - hw
            if d - T(o.GetDrill()) / 2 < HOLE_CLR + 0.005 or d - T(o.GetWidth(pcbnew.F_Cu)) / 2 < 0.155: return False
    return True
for v in [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']:
    vx, vy = T(v.GetPosition().x), T(v.GetPosition().y); dr = T(v.GetDrill()) / 2
    obs = [o for o in obstacles(v.GetNetCode()) if (o[0] == 's' and min(o[1][0], o[1][2]) - 1 < vx < max(o[1][0], o[1][2]) + 1 and min(o[1][1], o[1][3]) - 1 < vy < max(o[1][1], o[1][3]) + 1) or (o[0] == 'r' and o[1][0] - 1 < vx < o[1][2] + 1 and o[1][1] - 1 < vy < o[1][3] + 1)]
    if gap(vx, vy, dr, obs) >= HOLE_CLR - 0.001: continue
    best = None
    for r in [0.01 * i for i in range(1, 21)]:
        for a in range(24):
            x, y = vx + r * math.cos(a * math.pi / 12), vy + r * math.sin(a * math.pi / 12)
            g = gap(x, y, dr, obs)
            if g >= HOLE_CLR + 0.005 and drag_ok(v, vx, vy, x, y) and (best is None or g > best[0]): best = (g, x, y)
        if best: break
    if not best: print('via', v.GetNetname(), (round(vx, 3), round(vy, 3)), 'could not be nudged clear'); continue
    _, nx, ny = best
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetNetCode() == v.GetNetCode():
            if near(t.GetStart(), (vx, vy)): t.SetStart(P(nx, ny))
            if near(t.GetEnd(), (vx, vy)): t.SetEnd(P(nx, ny))
    v.SetPosition(P(nx, ny)); nudged += 1
    print('nudged via', v.GetNetname(), (round(vx, 3), round(vy, 3)), '->', (round(nx, 3), round(ny, 3)))
pcbnew.SaveBoard(sys.argv[2], b)
