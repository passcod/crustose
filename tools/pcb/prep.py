"""Describe the placed board for the router (router/main.rs): obstacles, holes, and what to connect.
prep.py board.kicad_pcb problem.txt"""
import sys, math, pcbnew
from place import LINKS, NOTCH, NOCU
T = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1]); out = []
LAY = {pcbnew.F_Cu: 'F', pcbnew.B_Cu: 'B'}
PLANES = ('GND', '+3V3')                        # inner planes: a pad only needs a via
POWER = ('VBUS', 'VIN', 'VSYS', 'VBAT', '/CELL+', '/CELL-', '/VBUS2', 'Net-(Q4-D)', 'Net-(Q5-D)', 'Net-(U7-VCC)', 'DAC_3V3', '/HP_L', '/LINE_L')
WIDE = {n: 0.3 for n in POWER} | {'Net-(U4-USB_DM)': 0.25, 'Net-(U4-USB_DP)': 0.25}
def width(net): return WIDE.get(net, 0.2)
def poly(ps):
    o = ps.Outline(0); return [(T(o.CPoint(i).x), T(o.CPoint(i).y)) for i in range(o.PointCount())]
def fmt(pts): return ' '.join(f'{x:.4f} {y:.4f}' for x, y in pts)
def inside(p, pts):
    r = False
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        if (ya > p[1]) != (yb > p[1]) and p[0] < (xb - xa) * (p[1] - ya) / (yb - ya) + xa: r = not r
    return r
items = []   # (net, layers, key points, polygon or None, name, plane-connected)
# KiCad lists things in the order of their random UUIDs: sort, so that the same board gives the same routes
NUM = {n: i + 1 for i, n in enumerate(sorted(x.GetNetname() for x in b.GetNetInfo().NetsByNetcode().values() if x.GetNetname()))}
num = lambda item: NUM.get(item.GetNetname(), 0)
FPS = sorted(b.GetFootprints(), key=lambda f: f.GetReference()); pos = lambda p: (p.x, p.y)
for f in FPS:
    for p in sorted(f.Pads(), key=lambda p: (p.GetNumber(), pos(p.GetPosition()))):
        q = (T(p.GetPosition().x), T(p.GetPosition().y)); net = num(p); d = max(T(p.GetDrillSize().x), T(p.GetDrillSize().y))
        ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        if not npth and not p.IsOnLayer(pcbnew.F_Cu): continue
        layers = 'FB' if d else 'F'; pts = poly(ps)
        out.append(f"{'NPTH' if npth else 'PAD'} {net} {layers} {'th' if d else 'smd'} {fmt(pts)}")
        if d: out.append(f'HOLE {q[0]:.4f} {q[1]:.4f} {d:.3f}')
        if net and not npth and not (p.GetNumber() == 'MP' and p.GetNetname() == 'GND'): items.append((net, layers, [q], pts, f'{f.GetReference()}.{p.GetNumber()}', bool(d) and p.GetNetname() in PLANES))
for t in sorted(b.GetTracks(), key=lambda t: (t.GetClass(), t.GetNetname(), pos(t.GetStart()), pos(t.GetEnd()))):
    net = num(t)
    if t.GetClass() == 'PCB_VIA':
        q = (T(t.GetPosition().x), T(t.GetPosition().y)); out.append(f'VIA {net} {q[0]:.4f} {q[1]:.4f}')
        items.append((net, 'FB', [q], [(q[0] + 0.2 * math.cos(a * math.pi / 4), q[1] + 0.2 * math.sin(a * math.pi / 4)) for a in range(8)], 'via', t.GetNetname() in PLANES))
    else:
        s, e = [(T(p.x), T(p.y)) for p in (t.GetStart(), t.GetEnd())]
        out.append(f'SEG {net} {LAY[t.GetLayer()]} {T(t.GetWidth())} {fmt([s, e])}'); items.append((net, LAY[t.GetLayer()], [s, e], None, 'track', False))
for z in sorted(b.Zones(), key=lambda z: (z.GetNetname(), z.GetLayer(), pos(z.GetPosition()), z.GetAssignedPriority())):
    if z.GetIsRuleArea() or z.GetLayer() not in LAY: continue
    pts = poly(z.Outline()); items.append((num(z), LAY[z.GetLayer()], [], pts, 'pour', False)); out.append(f'POUR {num(z)} {LAY[z.GetLayer()]} {fmt(pts)}')
# no tracks under metal connector shells or the buttons' fronts, close to screw heads and pegs, or where the debug
# header's GND pin needs room for its thermal spokes
for r in ((100, 119.4, 105.2, 128.6), (141.4, 100, 150.6, 104.2), (139.5, 114.0, 140.4, 116.2), *NOCU): out.append(f'KEEP F {fmt([(r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])])}')
out.append('KEEP B 139.5 114.0 140.4 114.0 140.4 116.2 139.5 116.2')
for L in 'FB': out.append(f'KEEP {L} {NOTCH[0] - 0.8} 100 {NOTCH[1] + 0.8} 100 {NOTCH[1] + 0.8} {100.8 + NOTCH[2]} {NOTCH[0] - 0.8} {100.8 + NOTCH[2]}')
for f in FPS:
    if f.GetReference().startswith('H'):
        x, y = T(f.GetPosition().x), T(f.GetPosition().y)
        for L in 'FB': out.append(f'KEEP {L} ' + fmt([(x + 2.6 * math.cos(a * math.pi / 12), y + 2.6 * math.sin(a * math.pi / 12)) for a in range(24)]))
# what is already joined
par = list(range(len(items)))
def find(i):
    while par[i] != i: i = par[i]
    return i
for i, A in enumerate(items):
    for j in range(i):
        B = items[j]
        if A[0] != B[0] or not set(A[1]) & set(B[1]): continue
        pour = 'pour' in (A[4], B[4]) and A[3] and B[3]   # a pour that only overlaps a pad's corner still joins it
        if (pour and (any(inside(p, B[3]) for p in A[3]) or any(inside(p, A[3]) for p in B[3]))) or (B[3] and any(inside(p, B[3]) for p in A[2])) or (A[3] and any(inside(p, A[3]) for p in B[2])) or any(math.dist(p, q) < 0.02 for p in A[2] for q in B[2]): par[find(i)] = find(j)
name = {i: n for n, i in NUM.items()}
comps = {}
for i, it in enumerate(items): comps.setdefault(it[0], {}).setdefault(find(i), []).append(it)
where = {it[4]: (it[0], it[2][0]) for it in items if '.' in it[4]}
def term(it): return f'{it[1]} {it[2][0][0]:.4f} {it[2][0][1]:.4f}'
linked = set()
for a, c in LINKS:
    n, p = where[a]; _, q = where[c]; linked.add(a)
    out.append(f'NET {n} 0.2 link:{a}-{c}'); out.append(f'T 0 F {fmt([p])}'); out.append(f'T 1 F {fmt([q])}')
for net, cs in sorted(comps.items(), key=lambda c: name[c[0]]):
    nn = name[net]
    if nn in PLANES:
        seen = set()   # USB-C ground contacts share pads: one via each spot
        for c in cs.values():
            if any(it[5] for it in c): continue
            for it in c:
                if '.' in it[4] and it[4] not in linked:
                    if len(c) > 1 and it[4].startswith('U4'): continue
                    if it[2][0] in seen: continue
                    seen.add(it[2][0])
                    out.append(f"FAN {net} {0.2 if it[4].startswith(('U4', 'U6', 'U9')) else 0.3} {fmt(it[2])} {it[4]}")
        continue
    whole = {}; keep = []
    for c in cs.values():
        k = [it for it in c if '.' in it[4] or it[4] == 'via']
        if k: keep.append(k); whole[id(k)] = c
    cs = keep
    if len(cs) < 2 or nn.startswith('unconnected'): continue
    out.append(f'NET {net} {width(nn)} {nn}')
    for k, c in enumerate(cs):
        for it in c: out.append(f'T {k} {term(it)}')
        for it in whole[id(c)]:   # anywhere well inside the net's own pour will do as an end, too
            if it[4] != 'pour': continue
            xs, ys = [p[0] for p in it[3]], [p[1] for p in it[3]]
            for x in range(int(min(xs)) - 1, int(max(xs)) + 2):
                for y in range(int(min(ys)) - 1, int(max(ys)) + 2):
                    if all(inside((x + 0.35 * math.cos(a), y + 0.35 * math.sin(a)), it[3]) for a in range(7)): out.append(f'T {k} {it[1]} {x} {y}')
out += [f'# {k} {v}' for k, v in sorted(name.items()) if v]
gnd = NUM['GND']
out.insert(0, f'BOARD 100 100 196 150 {gnd}')
open(sys.argv[2], 'w').write('\n'.join(out) + '\n'); print('problem', len(out))
