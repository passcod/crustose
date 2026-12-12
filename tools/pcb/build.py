"""Build crustose.kicad_pcb from the netlist: footprints, nets, outline, placement."""
import pcbnew, sys, math, json
import os
import netlist
from place import PLACE, NEAR, BOARD, KEEPOUT, ROWS, ROW_GAP, MECH
OUT = sys.argv[1]
comps, nets = netlist.load(os.environ.get('NETLIST', 'sch/net.net'))
b = pcbnew.BOARD()
b.SetCopperLayerCount(4)
b.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); b.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
mm = pcbnew.FromMM
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))
netobj = {}
for name in nets:
    n = pcbnew.NETINFO_ITEM(b, name); b.Add(n); netobj[name] = n
padnet = {(r, p): name for name, nodes in nets.items() for r, p in nodes}
def lib(fp):
    l, n = fp.split(':', 1)
    return ('../../customs.pretty' if l == 'customs' else f'/usr/share/kicad/footprints/{l}.pretty'), l, n
fps = {}
for ref, c in comps.items():
    p, l, n = lib(c['fp'])
    m = pcbnew.FootprintLoad(p, n)
    m.SetFPID(pcbnew.LIB_ID(l, n))
    m.SetReference(ref); m.SetValue(c['value'])
    m.SetPath(pcbnew.KIID_PATH('/' + c['uuid']))
    for k, v in c['props'].items():
        if k in ('LCSC',):
            m.SetField(k, v); f = m.GetField(k); f.SetVisible(False); f.SetLayer(pcbnew.F_Fab)
    r = m.Reference(); r.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); r.SetTextThickness(mm(0.15))
    m.SetField('Description', c['descr']); m.GetField('Description').SetVisible(False)
    m.SetField('Datasheet', c['fields'].get('Datasheet', '')); m.GetField('Datasheet').SetVisible(False)
    m.SetExcludedFromBOM('exclude_from_bom' in c['props'])
    if 'dnp' in c['props']:
        m.SetDNP(True)
    for pad in m.Pads():
        nm = padnet.get((ref, pad.GetNumber()))
        if nm: pad.SetNet(netobj[nm])
    b.Add(m); fps[ref] = m
# outline
x0, y0, x1, y1, rc = BOARD
def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05)); b.Add(s)
def arc(cx, cy, sx, sy, ang):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy)); s.SetStart(V(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T), True); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.05)); b.Add(s)
seg((x0 + rc, y0), (x1 - rc, y0)); seg((x1, y0 + rc), (x1, y1 - rc)); seg((x1 - rc, y1), (x0 + rc, y1)); seg((x0, y1 - rc), (x0, y0 + rc))
arc(x1 - rc, y0 + rc, x1 - rc, y0, 90); arc(x1 - rc, y1 - rc, x1, y1 - rc, 90); arc(x0 + rc, y1 - rc, x0 + rc, y1, 90); arc(x0 + rc, y0 + rc, x0, y0 + rc, 90)
# placement
def crt(m, grow=0.0):
    c = m.GetCourtyard(pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else m.GetBoundingBox(False)
    return (pcbnew.ToMM(bb.GetLeft()) - grow, pcbnew.ToMM(bb.GetTop()) - grow, pcbnew.ToMM(bb.GetRight()) + grow, pcbnew.ToMM(bb.GetBottom()) + grow)
def setpos(m, x, y, rot):
    m.SetOrientationDegrees(0); m.SetPosition(V(x, y)); m.SetOrientationDegrees(rot)
placed = []
for ref, (fp, x, y) in MECH.items():
    p, l, n = lib(fp); m = pcbnew.FootprintLoad(p, n); m.SetFPID(pcbnew.LIB_ID(l, n))
    m.SetReference(ref); m.Reference().SetVisible(False); b.Add(m); fps[ref] = m
    setpos(m, x, y, 0); placed.append((ref, crt(m)))
def overl(a, c): return not (a[2] <= c[0] or c[2] <= a[0] or a[3] <= c[1] or c[3] <= a[1])
for ref, (x, y, rot) in PLACE.items():
    setpos(fps[ref], x, y, rot); placed.append((ref, crt(fps[ref])))

# Rows of passives around a chip: each row lies along one side, inner courtyard edges aligned,
# one orientation per row, each part opposite its pin, spread apart with least movement (PAV).
SIDES = {'R': (1, 0), 'L': (-1, 0), 'T': (0, -1), 'B': (0, 1)}
def chip_pin(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num: q = p.GetPosition(); return pcbnew.ToMM(q.x), pcbnew.ToMM(q.y), p.GetNetname()
    raise KeyError((ref, num))
def pav(d, s):
    # minimise sum (c_i - d_i)^2 subject to c_{i+1} - c_i >= s_{i+1} - s_i
    z = [di - si for di, si in zip(d, s)]; blocks = []
    for v in z:
        blocks.append([v, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            a = blocks.pop(); blocks[-1][0] += a[0]; blocks[-1][1] += a[1]
    out = []
    for tot, n in blocks: out += [tot / n] * n
    return [o + si for o, si in zip(out, s)]
for chip, side, inner, orient, items in ROWS:
    cx, cy = (pcbnew.ToMM(fps[chip].GetPosition().x), pcbnew.ToMM(fps[chip].GetPosition().y))
    ox, oy = SIDES[side]; along_x = oy != 0
    base = 0 if along_x else 90               # 0402 pads lie along x at rotation 0
    rot0 = base if orient == 'par' else base + 90
    info = []
    for ref, pin in items:
        px, py, pnet = chip_pin(chip, pin)
        m = fps[ref]
        best = None
        for rot in (rot0, rot0 + 180):
            setpos(m, cx + ox * 6, cy + oy * 6, rot % 360)
            pad = [p for p in m.Pads() if p.GetNetname() == pnet]
            pad = pad[0] if pad else list(m.Pads())[0]
            q = pad.GetPosition(); dq = math.hypot(pcbnew.ToMM(q.x) - px, pcbnew.ToMM(q.y) - py)
            if best is None or dq < best[0]: best = (dq, rot % 360)
        setpos(m, 0, 0, best[1]); bb = crt(m)
        w = (bb[2] - bb[0]) if along_x else (bb[3] - bb[1])
        dep = (bb[3] - bb[1]) if along_x else (bb[2] - bb[0])
        info.append([ref, (px - cx) if along_x else (py - cy), w, dep, best[1]])
    info.sort(key=lambda r: r[1])
    s = [0.0]
    for a, c in zip(info, info[1:]): s.append(s[-1] + (a[2] + c[2]) / 2 + ROW_GAP)
    pos = pav([r[1] for r in info], s)
    for (ref, des, w, dep, rot), a in zip(info, pos):
        off = inner + dep / 2
        x = cx + (a if along_x else ox * off); y = cy + (oy * off if along_x else a)
        setpos(fps[ref], round(x, 3), round(y, 3), rot); bb = crt(fps[ref])
        for r2, o in placed:
            if overl(bb, o): print('row overlap', ref, r2)
        placed.append((ref, bb))
def padpos(ref, num):
    for p in fps[ref].Pads():
        if p.GetNumber() == num: q = p.GetPosition(); return pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
    raise KeyError((ref, num))
EDGE_M = 1.8  # auto-placed courtyards stay this far from the edge
inside = (x0 + EDGE_M, y0 + EDGE_M, x1 - EDGE_M, y1 - EDGE_M)
log = []
rowed = {r for *_, items in ROWS for r, _ in items}
for ref, (tref, tpad, rot, dx, dy) in NEAR.items():
    if ref in rowed: continue
    m = fps[ref]; tx, ty = padpos(tref, tpad)
    if dx == 'o':
        cx, cy = PLACE['U4'][:2]; vx, vy = tx - cx, ty - cy
        if abs(vx) > abs(vy): tx += math.copysign(dy, vx)
        else: ty += math.copysign(dy, vy)
    else: tx += dx; ty += dy
    best = None
    for r in [i * 0.25 for i in range(0, 80)]:
        n = max(1, int(2 * math.pi * r / 0.25))
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = round((tx + r * math.cos(a)) * 4) / 4, round((ty + r * math.sin(a)) * 4) / 4
            setpos(m, x, y, rot); bb = crt(m, 0.1)
            if bb[0] < inside[0] or bb[1] < inside[1] or bb[2] > inside[2] or bb[3] > inside[3]: continue
            if any(overl(bb, o) for _, o in placed): continue
            if any(overl(bb, k_) for k_ in KEEPOUT): continue
            best = (x, y); break
        if best: break
    setpos(m, *best, rot); placed.append((ref, crt(m))); log.append((ref, best, round(math.hypot(best[0] - tx, best[1] - ty), 2)))
for l in log:
    if l[2] > 3: print('far', l)
def zone(net, layer, inset=0.5):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(netobj[net])
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0 + inset, y0 + inset), (x1 - inset, y0 + inset), (x1 - inset, y1 - inset), (x0 + inset, y1 - inset)):
        o.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.25)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3)); z.SetAssignedPriority(0)
    b.Add(z); return z
def via(x, y, net):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(0.4)); v.SetDrill(mm(0.3)); v.SetNet(netobj[net]); b.Add(v)
ux, uy = pcbnew.ToMM(fps['U1'].GetPosition().x), pcbnew.ToMM(fps['U1'].GetPosition().y)
for dx in (-0.6, 0.6):
    for dy in (-1.1, 0, 1.1): via(ux + dx, uy + dy, 'GND')
ux, uy = pcbnew.ToMM(fps['U4'].GetPosition().x), pcbnew.ToMM(fps['U4'].GetPosition().y)
for dx in (-1.0, 0, 1.0):
    for dy in (-1.0, 0, 1.0): via(ux + dx, uy + dy, 'GND')
zone('GND', pcbnew.In1_Cu); zone('+3V3', pcbnew.In2_Cu)
# RP2350 core regulator copper, copied from the Raspberry Pi RP2350A minimal design R4 (F.Cu zones, tracks
# and vias around L1/C7/C6/C9/R3 there). Theirs has the chip at (100,100) rot 0; ours is rotated 180 degrees.
def T(x, y): return (227 - x, 210.5 - y)
LXN = [n for n in netobj if 'VREG_LX' in n][0]; AVN = [n for n in netobj if 'VREG_AVDD' in n][0]
REG_ZONES = [
    (LXN, [(101.9,96.85),(101.9,96.05),(101.85,96.0),(101.85,93.85),(102.35,93.35),(102.35,91.95),(103.05,91.95),(103.05,93.65),(102.75,93.95),(102.3,93.95),(102.15,94.1),(102.15,96.0),(102.1,96.05),(102.1,96.85)]),
    ('+1V1', [(101.65,94.7),(101.65,91.95),(100.95,91.95),(100.95,93.8),(101.25,94.1),(101.25,94.25),(101.05,94.25),(100.7,93.9),(100.5,93.9),(100.2,94.2),(100.2,94.8),(100.5,95.1),(101.0,95.1),(101.0,94.9),(101.55,94.9),(101.55,94.7)]),
    ('GND', [(102.3,96.85),(102.3,95.15),(102.45,95.15),(102.45,94.7),(102.3,94.7),(102.3,94.2),(103.1,94.2),(103.4,94.5),(103.4,95.25),(102.5,96.15),(102.5,96.85)]),
    ('+3V3', [(101.5,97.3),(101.5,95.95),(101.25,95.7),(101.25,95.15),(101.7,95.15),(101.7,97.3)]),
]
import json; json.dump([[T(x, y) for x, y in pts] for net, pts in REG_ZONES], open('regzones.json', 'w'))
for net, pts in REG_ZONES:
    z = pcbnew.ZONE(b); z.SetLayer(pcbnew.F_Cu); z.SetNet(netobj[net]); z.SetZoneName('reg')
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(*[mm(v) for v in T(x, y)])
    z.SetLocalClearance(mm(0.15)); z.SetMinThickness(mm(0.15)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER); z.SetAssignedPriority(10); b.Add(z)
def track(pts, w, net, layer=pcbnew.F_Cu):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*T(xa, ya))); t.SetEnd(V(*T(xb, yb))); t.SetWidth(mm(w))
        t.SetLayer(layer); t.SetNet(netobj[net]); b.Add(t)
track([(101.2,96.562),(101.175,95.875),(100.925,95.625),(100.925,94.875)], 0.15, '+1V1')
track([(102.8,96.562),(102.8,96.4),(103.64,95.56),(103.64,95.03),(104.2,94.47),(104.2,93.61)], 0.2, AVN)
track([(104.2,95.43),(104.2,95.8),(103.85,96.15)], 0.4, 'GND')
for x, y in ((103.1,95.1),(103.85,96.15),(103.1,94.5)): via(*T(x, y), 'GND')
for x, y in ((100.5,94.2),(100.5,94.8)): via(*T(x, y), '+1V1')
track([(100.5,94.2),(100.5,94.8)], 0.6, '+1V1', pcbnew.B_Cu)   # theirs runs on under the chip; the router takes it from here
pcbnew.SaveBoard(OUT, b)
print('saved', OUT, len(fps))
