"""Build crustose.kicad_pcb from the netlist: footprints, nets, outline, placement."""
import pcbnew, sys, math, json
import os
import netlist
from place import PLACE, BOARD, NOTCH, NOCU, MECH, POURS, VIAS, TRACKS, BRIDGES, reg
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
nx0, nx1, nd, nr = NOTCH
seg((x0 + rc, y0), (nx0, y0)); seg((nx0, y0), (nx0, y0 + nd - nr)); arc(nx0 + nr, y0 + nd - nr, nx0, y0 + nd - nr, -90)
seg((nx0 + nr, y0 + nd), (nx1 - nr, y0 + nd)); arc(nx1 - nr, y0 + nd - nr, nx1 - nr, y0 + nd, -90)
seg((nx1, y0 + nd - nr), (nx1, y0)); seg((nx1, y0), (x1 - rc, y0))
seg((x1, y0 + rc), (x1, y1 - rc)); seg((x1 - rc, y1), (x0 + rc, y1)); seg((x0, y1 - rc), (x0, y0 + rc))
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

missing = sorted(set(comps) - set(PLACE))
assert not missing, missing
for i, (r1, c1) in enumerate(placed):
    for r2, c2 in placed[i + 1:]:
        if overl(c1, c2): print('courtyards overlap', r1, r2)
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
ux, uy = pcbnew.ToMM(fps['U9'].GetPosition().x), pcbnew.ToMM(fps['U9'].GetPosition().y)
for dx in (-1.1, 0, 1.1):
    for dy in (-1.1, 0, 1.1): via(ux + dx, uy + dy, 'GND')
zone('GND', pcbnew.In1_Cu); zone('+3V3', pcbnew.In2_Cu)
# RP2350 core regulator copper, copied from the Raspberry Pi RP2350A minimal design R4 (F.Cu zones, tracks
# and vias around L1/C7/C6/C9/R3 there), turned with U4 (place.py's reg()).
T = reg
LXN = [n for n in netobj if 'VREG_LX' in n][0]; AVN = [n for n in netobj if 'VREG_AVDD' in n][0]
REG_ZONES = [
    (LXN, [(101.9,96.85),(101.9,96.05),(101.85,96.0),(101.85,93.85),(102.35,93.35),(102.35,91.95),(103.05,91.95),(103.05,93.65),(102.75,93.95),(102.3,93.95),(102.15,94.1),(102.15,96.0),(102.1,96.05),(102.1,96.85)]),
    ('+1V1', [(101.65,94.7),(101.65,91.95),(100.95,91.95),(100.95,93.8),(101.25,94.1),(101.25,94.25),(101.05,94.25),(100.7,93.9),(100.5,93.9),(100.2,94.2),(100.2,94.8),(100.5,95.1),(101.0,95.1),(101.0,94.9),(101.55,94.9),(101.55,94.7)]),
    ('GND', [(102.3,96.85),(102.3,95.15),(102.45,95.15),(102.45,94.7),(102.3,94.7),(102.3,94.2),(103.1,94.2),(103.4,94.5),(103.4,95.25),(102.5,96.15),(102.5,96.85)]),
    ('+3V3', [(101.5,97.3),(101.5,95.95),(101.25,95.7),(101.25,95.15),(101.7,95.15),(101.7,97.3)]),
]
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
track([(101.2,96.562),(101.175,95.875),(100.925,95.625),(100.925,94.875)], 0.16, '+1V1')
track([(102.8,96.562),(102.8,96.4),(103.64,95.56),(103.64,95.03),(104.2,94.47),(104.2,93.61)], 0.2, AVN)
track([(104.2,95.43),(104.2,95.8),(103.85,96.15)], 0.4, 'GND')
for x, y in ((103.1,95.1),(103.85,96.15),(103.1,94.5)): via(*T(x, y), 'GND')
for x, y in ((100.5,94.2),(100.5,94.8)): via(*T(x, y), '+1V1')
track([(101.6,96.9),(101.6,97.65)], 0.2, '+3V3'); via(*T(101.6, 97.65), '+3V3')   # VREG_VIN to the 3.3 V plane, between the pins and the exposed pad
# USB from pins 51/52 round the +1V1 copper to the series resistors
DM, DP = [next(n for n in netobj if n.endswith(k)) for k in ('USB_DM)', 'USB_DP)')]
track([(100.8,96.56),(100.8,96.0),(100.2,95.4),(100.0,95.4),(99.6,95.0),(99.6,93.42)], 0.2, DM)
track([(100.4,96.56),(100.4,96.1),(100.1,95.8),(99.87,95.8),(98.1,94.03),(98.1,93.42)], 0.2, DP)
track([(100.5,94.2),(100.5,94.8)], 0.6, '+1V1', pcbnew.B_Cu)
# In1 cut away under VREG_LX and its end of L1 (RP2350 datasheet 6.3.8.1, figure 27)
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('LX cut-out'); z.SetLayer(pcbnew.In1_Cu)
z.SetDoNotAllowZoneFills(True)
for off in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints): off(False)
o = z.Outline(); o.NewOutline()
for x, y in ((101.7, 96.95), (101.7, 91.8), (103.2, 91.8), (103.2, 93.9), (102.75, 94.15), (102.75, 96.95)): o.Append(*[mm(v) for v in T(x, y)])
b.Add(z)
for xa, ya, xb, yb in NOCU:
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('button'); z.SetLayer(pcbnew.F_Cu)
    for off in (z.SetDoNotAllowPads, z.SetDoNotAllowFootprints): off(False)
    for on in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowZoneFills): on(True)
    o = z.Outline(); o.NewOutline()
    for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb)): o.Append(mm(x), mm(y))
    b.Add(z)
# power pours, their vias, and the hand-drawn tracks from place.py
LAY = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
for i, (net, layer, pts) in enumerate(POURS):
    z = pcbnew.ZONE(b); z.SetLayer(LAY[layer]); z.SetNet(netobj[net]); z.SetZoneName('power')
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER); z.SetAssignedPriority(20 + i); b.Add(z)
for net, pts in VIAS:
    for x, y in pts: via(x, y, net)
def line(net, w, pts, layer=pcbnew.F_Cu):
    for p0, p1 in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*p0)); t.SetEnd(V(*p1)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(netobj[net]); b.Add(t)
for net, w, pts in TRACKS: line(net, w, pts)
def pad_at(ref, num):
    p = [p for p in fps[ref].Pads() if p.GetNumber() == num][0]; q = p.GetPosition(); return p.GetNetname(), (pcbnew.ToMM(q.x), pcbnew.ToMM(q.y))
for ref, a, c in BRIDGES:
    net, p0 = pad_at(ref, a); line(net, 0.2, [p0, pad_at(ref, c)[1]])
pcbnew.SaveBoard(OUT, b)
print('saved', OUT, len(fps))
