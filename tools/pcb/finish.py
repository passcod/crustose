"""Placed board + routes -> finished board: tracks and vias, outer GND pours, silkscreen, GND stitching.
finish.py placed.kicad_pcb routes.txt out.kicad_pcb"""
import pcbnew, sys, math
from place import reg
b = pcbnew.LoadBoard(sys.argv[1]); MM, T = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
LAY = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}
HAND = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'GND']   # drawn in place.py and build.py
gnd = b.FindNet('GND'); DRILL, DIA = 0.3, 0.4
def mkvia(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(MM(DIA)); v.SetDrill(MM(DRILL)); v.SetNet(net); b.Add(v)
for line in open(sys.argv[2]):
    w = line.split('\t'); net = b.FindNet(w[1]); assert net, w[1]; f = [float(x) for x in w[-1].split()]
    if w[0] == 'VIA': mkvia(*f, net)
    else:
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(f[1], f[2])); t.SetEnd(V(f[3], f[4])); t.SetWidth(MM(f[0])); t.SetLayer(LAY[w[2]]); t.SetNet(net); b.Add(t)

# hand-placed signal vias that the routes met on the front only: not needed
for v in [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() not in ('GND', '+3V3')]:
    q = v.GetPosition(); n = v.GetNetname()
    if any(z.GetNetname() == n and z.GetLayer() == pcbnew.B_Cu for z in b.Zones()): continue
    if not any(t.GetClass() == 'PCB_TRACK' and t.GetNetname() == n and t.GetLayer() == pcbnew.B_Cu and t.HitTest(q) for t in b.GetTracks()): b.Remove(v)

# GND pours on the outer layers. The F.Cu one stays off the core regulator, whose own GND copper joins the
# plane only at its vias (RP2350 datasheet 6.3.8.1), and off VREG_LX and L1.
pours = []
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    o = z.Outline(); o.NewOutline()
    for x, y in ((100.5, 100.5), (195.5, 100.5), (195.5, 149.5), (100.5, 149.5)): o.Append(MM(x), MM(y))
    if layer == pcbnew.F_Cu:
        o.NewHole()
        for p in ((99.9, 91.5), (103.65, 91.5), (103.65, 97.2), (99.9, 97.2)): q = reg(*p); o.Append(MM(q[0]), MM(q[1]), 0, 0)
    z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.3))
    z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(MM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z); pours.append(z)

# How GND pads join the pour. Through-hole pins: thermal spokes, for hand soldering (J2's shell, in the pour's narrow
# strip along the edge: solid). 0402 parts: spokes too, as a pad solid in a big pour wets later than the other one and can
# tombstone the part; the pour then does the joining, so the router's own track from the pad to its via goes away. Where
# fewer than two spokes fit, or a hand-drawn track is there, the pad is solid instead: never spokes and a track together.
# Everything bigger: solid.
FULL = pcbnew.ZONE_CONNECTION_FULL; small = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() != 'GND': continue
        if p.GetDrillSize().x:
            if f.GetReference() == 'J2': p.SetLocalZoneConnection(FULL)
        elif '0402' in f.GetFPID().GetUniStringLibItemName() and not any(p.HitTest(e) for t in HAND for e in (t.GetStart(), t.GetEnd())): small.append(p)
        else: p.SetLocalZoneConnection(FULL)
own = {}
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'GND' and t.GetLayer() == pcbnew.F_Cu:
        for i, p in enumerate(small):
            if p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd()): own.setdefault(i, []).append((T(t.GetStart().x), T(t.GetStart().y), T(t.GetEnd().x), T(t.GetEnd().y), t.GetWidth())); b.Remove(t); break
def spokes(p, fill):
    bb = p.GetBoundingBox(); c = bb.Centre(); g = MM(0.2)
    return sum(fill.Contains(pcbnew.VECTOR2I(x, y)) for x, y in ((bb.GetLeft() - g, c.y), (bb.GetRight() + g, c.y), (c.x, bb.GetTop() - g), (c.x, bb.GetBottom() + g)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); front = pours[0].GetFilledPolysList(pcbnew.F_Cu); k = 0
for i, p in enumerate(small):
    if spokes(p, front) >= 2: k += 1; continue
    p.SetLocalZoneConnection(FULL)
    for xa, ya, xb, yb, w in own.get(i, []):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(xa, ya)); t.SetEnd(V(xb, yb)); t.SetWidth(w); t.SetLayer(pcbnew.F_Cu); t.SetNet(gnd); b.Add(t)
print(f'0402 GND pads: {k} on spokes, {len(small) - k} solid')
import silk, fabtext; silk.labels(b); silk.fix(b); fabtext.fab(b)   # port labels first, then references around them

# --- stitching: GND vias where both outer pours have room, clear of every pad and hole
filler = pcbnew.ZONE_FILLER(b)
holes = [(T(t.GetPosition().x), T(t.GetPosition().y), DRILL / 2) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pads = []
for f in b.GetFootprints():
    for p in f.Pads():
        d = max(p.GetDrillSize().x, p.GetDrillSize().y); q = p.GetPosition(); bb = p.GetBoundingBox()
        if d: holes.append((T(q.x), T(q.y), T(d) / 2))
        pads.append((T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom())))
heads = [(T(f.GetPosition().x), T(f.GetPosition().y)) for f in b.GetFootprints() if f.GetReference().startswith('H')]
def ok(x, y, gap, fills):
    if any(math.hypot(x - hx, y - hy) < hr + DRILL / 2 + gap for hx, hy, hr in holes): return False
    if any(math.hypot(max(p[0] - x, 0, x - p[2]), max(p[1] - y, 0, y - p[3])) < 0.35 for p in pads): return False
    if any(math.hypot(x - hx, y - hy) < 2.9 for hx, hy in heads): return False
    ring = [(x, y)] + [(x + 0.3 * math.cos(a * math.pi / 8), y + 0.3 * math.sin(a * math.pi / 8)) for a in range(16)]
    return all(f.Contains(V(px, py)) for f in fills for px, py in ring)
def fill(mode):
    for z in pours: z.SetIslandRemovalMode(mode)
    filler.Fill(b.Zones()); return [z.GetFilledPolysList(z.GetLayer()) for z in pours]
fills = fill(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
X0, Y0, X1, Y1, IN = 100, 100, 196, 150, 1.0
steps = lambda a, c, p: [a + (c - a) * i / round((c - a) / p) for i in range(round((c - a) / p) + 1)]
edge = [(x, y) for x in steps(X0 + IN, X1 - IN, 3) for y in (Y0 + IN, Y1 - IN)] + [(x, y) for y in steps(Y0 + IN, Y1 - IN, 3)[1:-1] for x in (X0 + IN, X1 - IN)]
grid = [(X0 + 4 + 4 * i, Y0 + 4 + 4 * j) for i in range(23) for j in range(12)]
n = 0
for x, y in edge + grid:
    if ok(x, y, 0.9, fills): mkvia(x, y, gnd); holes.append((x, y, DRILL / 2)); n += 1
print('stitching vias:', n)
# pieces of pour the fill would drop for want of a connection: one via each where one fits
def key(o): c = o.BBox().Centre(); return round(T(c.x), 2), round(T(c.y), 2)
kept = [{key(f.Outline(i)) for i in range(f.OutlineCount())} for f in fill(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)]
allf = fill(pcbnew.ISLAND_REMOVAL_MODE_NEVER); r = 0
for k, f in enumerate(allf):
    for i in range(f.OutlineCount()):
        o = f.Outline(i)
        if key(o) in kept[k] or abs(o.Area()) < 1e12: continue
        one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(o); bb = o.BBox()
        spots = [(T(bb.GetX()) + 0.1 * u, T(bb.GetY()) + 0.1 * v) for u in range(int(T(bb.GetWidth()) * 10)) for v in range(int(T(bb.GetHeight()) * 10))]
        for x, y in spots:
            if ok(x, y, 0.25, (one, allf[1 - k])): mkvia(x, y, gnd); holes.append((x, y, DRILL / 2)); r += 1; break
print('island vias:', r)
fill(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.SaveBoard(sys.argv[3], b)
