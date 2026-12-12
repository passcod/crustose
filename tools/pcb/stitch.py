# Add GND stitching vias where the F.Cu and B.Cu GND fills both have room.
import pcbnew, sys, math
b = pcbnew.LoadBoard(sys.argv[1])
MM = pcbnew.FromMM
gnd = b.FindNet('GND')
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
fills = []
for z in b.Zones():
    if z.GetNetname() == 'GND' and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
        fills.append(z.GetFilledPolysList(z.GetLayer()))
VR, MARGIN, DRILL, DIA = 0.2, 0.08, 0.3, 0.4
def inside(x, y):
    pts = [(x, y)] + [(x + (VR+MARGIN)*math.cos(a*math.pi/8), y + (VR+MARGIN)*math.sin(a*math.pi/8)) for a in range(16)]
    return all(f.Contains(pcbnew.VECTOR2I(MM(px), MM(py))) for f in fills for px, py in pts)
holes = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        holes.append((pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y), pcbnew.ToMM(t.GetDrillValue())/2))
for f in b.GetFootprints():
    for p in f.Pads():
        d = p.GetDrillSize()
        if d.x > 0:
            holes.append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(max(d.x, d.y))/2))
def holes_ok(x, y, gap):
    return all(math.hypot(x-hx, y-hy) >= hr + DRILL/2 + gap for hx, hy, hr in holes)
X0, Y0, X1, Y1 = 100, 100, 196, 150

# --- helpers for free-space checks against other nets' copper on the outer layers
def segd(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
def copper(net):
    """Other-net copper per outer layer: {layer: [(kind, geometry, half-width)]}."""
    out = {pcbnew.F_Cu: [], pcbnew.B_Cu: []}
    for t in b.GetTracks():
        if t.GetNetname() == net: continue
        if t.GetClass() == 'PCB_VIA':
            g = ('c', (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2)
            out[pcbnew.F_Cu].append(g); out[pcbnew.B_Cu].append(g)
        elif t.GetLayer() in out:
            s_, e_ = t.GetStart(), t.GetEnd()
            out[t.GetLayer()].append(('s', (pcbnew.ToMM(s_.x), pcbnew.ToMM(s_.y), pcbnew.ToMM(e_.x), pcbnew.ToMM(e_.y)), pcbnew.ToMM(t.GetWidth()) / 2))
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == net: continue
            bb = p.GetBoundingBox()
            g = ('r', (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())), 0)
            for L in out:
                if p.IsOnLayer(L) or p.GetDrillSize().x > 0: out[L].append(g)
    return out
def clear(cu, x, y, r):
    for k, g, hw in cu:
        if k == 'c' and math.hypot(x - g[0], y - g[1]) < r + hw: return False
        if k == 's' and segd(x, y, *g) < r + hw: return False
        if k == 'r' and (g[0] - r < x < g[2] + r and g[1] - r < y < g[3] + r): return False
    return True
def mkvia(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    v.SetWidth(MM(DIA)); v.SetDrill(MM(DRILL)); v.SetNet(net); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    b.Add(v); holes.append((x, y, DRILL / 2)); return v
def mktrack(x0, y0, x1, y1, layer, w, net):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
    t.SetLayer(layer); t.SetWidth(MM(w)); t.SetNet(net); b.Add(t)

# --- power vias: each gets two more vias beside it, tied in on both outer layers
PWR = ('VBUS', 'VIN', 'VSYS', 'VBAT', '/CELL+', '/CELL-', '/Q2_DRAIN', 'Net-(D3-A)', 'Net-(U3-VO)')
CLR = 0.2
pv = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() in PWR]
extra = 0
def nearest_same(net, L, x, y):
    """Nearest point of same-net copper on layer L (track, via, or pad centre)."""
    best = None
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        if t.GetClass() == 'PCB_VIA':
            q = (pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y))
        elif t.GetLayer() == L:
            ax, ay, bx, by = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            dx, dy = bx - ax, by - ay; LL = dx * dx + dy * dy
            u = 0 if LL == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / LL)); q = (ax + u * dx, ay + u * dy)
        else: continue
        d = math.hypot(x - q[0], y - q[1])
        if best is None or d < best[0]: best = (d, q)
    return best
for v in pv:
    net = v.GetNet(); nn = v.GetNetname(); x0, y0 = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
    cu = copper(nn); got = []
    for r in (0.6, 0.7, 0.8, 0.9, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4):
        for k in range(32):
            if len(got) == 2: break
            a = k * math.pi / 16; x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
            if not (X0 + 1.5 < x < X1 - 1.5 and Y0 + 1.5 < y < Y1 - 1.5): continue
            if not holes_ok(x, y, 0.25): continue
            if not all(clear(cu[L], x, y, DIA / 2 + CLR) for L in cu): continue
            if any(math.hypot(x - gx, y - gy) < 0.65 for gx, gy in got): continue
            stubs = []
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                nb = nearest_same(nn, L, x, y)
                opts = ([nb[1]] if nb and nb[0] <= 1.6 else []) + [(x0, y0)]   # nearest same-net copper, else back to the via
                for qx, qy in opts:
                    sl = math.hypot(qx - x, qy - y)   # the stub's far end sits on existing copper: check only up to 0.3 mm short of it
                    if all(clear(cu[L], x + (qx - x) * f, y + (qy - y) * f, 0.2 + CLR) for f in (0.2, 0.4, 0.6, 0.8, 1.0) if sl * (1 - f) >= 0.3 or f == 0.2):
                        stubs.append((L, qx, qy)); break
            if len(stubs) != 2: continue
            mkvia(x, y, net); got.append((x, y)); extra += 1
            for L, qx, qy in stubs:
                if math.hypot(qx - x, qy - y) > 0.01: mktrack(x, y, qx, qy, L, 0.4, net)
            cu = copper(nn)
    if len(got) < 2: print('power via', nn, (round(x0, 2), round(y0, 2)), 'only', len(got), 'extra')
print('power vias added:', extra, 'beside', len(pv))
filler.Fill(b.Zones())
fills = [z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if z.GetNetname() == 'GND' and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]

# --- return-path GND via next to each signal via
gv = [(pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND']
sv = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() not in PWR + ('GND', '+3V3')]
ret = 0; miss = []
for v in sv:
    x0, y0 = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
    if any(math.hypot(x0 - gx, y0 - gy) < 1.2 for gx, gy in gv): continue
    done = False
    for r in (0.75, 0.9, 1.05, 1.2):
        for k in range(24):
            a = k * math.pi / 12; x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
            if inside(x, y) and holes_ok(x, y, 0.25):
                mkvia(x, y, gnd); gv.append((x, y)); ret += 1; done = True; break
        if done: break
    if not done: miss.append(v.GetNetname())
print('return GND vias added:', ret, 'for', len(sv), 'signal vias; no room for', len(miss))
cands = []
E_IN, E_PITCH = 1.3, 2.5
def edge(a, b_, n):
    return [a + (b_-a)*i/n for i in range(n+1)]
nx = round((X1-X0-2*E_IN)/E_PITCH); ny = round((Y1-Y0-2*E_IN)/E_PITCH)
for x in edge(X0+E_IN, X1-E_IN, nx):
    cands += [(x, Y0+E_IN), (x, Y1-E_IN)]
for y in edge(Y0+E_IN, Y1-E_IN, ny)[1:-1]:
    cands += [(X0+E_IN, y), (X1-E_IN, y)]
G = 4.0
y = Y0 + 4.0
while y < Y1 - 3:
    x = X0 + 4.0
    while x < X1 - 3:
        cands.append((x, y)); x += G
    y += G
added = 0
for x, y in cands:
    if inside(x, y) and holes_ok(x, y, 1.0):
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetWidth(MM(DIA)); v.SetDrill(MM(DRILL)); v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        b.Add(v); holes.append((x, y, DRILL/2)); added += 1

# Island rescue: put a GND via in each pour island the fill would remove.
def gnd_fills(mode):
    for z in b.Zones(): z.SetIslandRemovalMode(mode)
    filler.Fill(b.Zones())
    return {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in b.Zones()
            if z.GetNetname() == 'GND' and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)}
def key(o):
    c = o.BBox().Centre(); return (round(pcbnew.ToMM(c.x), 2), round(pcbnew.ToMM(c.y), 2))
rescued = 0
for _ in range(3):
    kept = {L: {key(f.Outline(i)) for i in range(f.OutlineCount())} for L, f in gnd_fills(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS).items()}
    allf = gnd_fills(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    progress = False
    for L, f in allf.items():
        other = allf[pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu]
        for i in range(f.OutlineCount()):
            o = f.Outline(i)
            if key(o) in kept[L] or abs(o.Area()) < 0.5e12: continue
            bb = o.BBox(); best = None
            x = pcbnew.ToMM(bb.GetX())
            while x <= pcbnew.ToMM(bb.GetRight()) and best is None:
                y = pcbnew.ToMM(bb.GetY())
                while y <= pcbnew.ToMM(bb.GetBottom()):
                    pts = [(x, y)] + [(x + (VR+MARGIN)*math.cos(a*math.pi/8), y + (VR+MARGIN)*math.sin(a*math.pi/8)) for a in range(16)]
                    if all(o.PointInside(pcbnew.VECTOR2I(MM(px), MM(py))) and other.Contains(pcbnew.VECTOR2I(MM(px), MM(py))) for px, py in pts) and holes_ok(x, y, 0.3):
                        best = (x, y); break
                    y += 0.1
                x += 0.1
            if best:
                v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(best[0]), MM(best[1])))
                v.SetWidth(MM(DIA)); v.SetDrill(MM(DRILL)); v.SetNet(gnd); v.SetViaType(pcbnew.VIATYPE_THROUGH)
                b.Add(v); holes.append((best[0], best[1], DRILL/2)); rescued += 1; progress = True
                print('rescued island', pcbnew.LayerName(L) if hasattr(pcbnew,'LayerName') else L, key(o), 'via at', tuple(round(c, 2) for c in best))
    if not progress: break
for z in b.Zones(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
print('island vias added:', rescued)
filler.Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
print('stitching vias added:', added, 'of', len(cands))
