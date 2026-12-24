"""Checks DRC does not make: audit.py board.kicad_pcb
Vias in or against pads, sharp corners, T junctions, signal vias without a GND via, tracks under the USB-C shells, stubs."""
import pcbnew, sys, math, collections
T = pcbnew.ToMM; b = pcbnew.LoadBoard(sys.argv[1]); xy = lambda p: (T(p.x), T(p.y))
vias = [(xy(t.GetPosition()), t.GetNetname()) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
segs = [(xy(t.GetStart()), xy(t.GetEnd()), t.GetLayer(), t.GetNetname(), T(t.GetWidth())) for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
pads = [(f.GetReference(), p) for f in b.GetFootprints() for p in f.Pads()]
near = 0
for q, n in vias:
    for r, p in pads:
        if p.GetDrillSize().x or not p.IsOnLayer(pcbnew.F_Cu): continue
        if min(p.GetSize().x, p.GetSize().y) > pcbnew.FromMM(2) and r in ('U1', 'U4', 'U9'): continue   # exposed pads
        c = xy(p.GetPosition()); a = math.radians(p.GetOrientationDegrees()); dx, dy = q[0] - c[0], q[1] - c[1]
        u, v = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        d = math.hypot(max(abs(u) - T(p.GetSize().x) / 2, 0), max(abs(v) - T(p.GetSize().y) / 2, 0)) - 0.2
        if d < 0.09: near += 1; print('  via at pad', r, p.GetNumber(), n, [round(k, 2) for k in q], round(d, 3))
print('vias', len(vias), 'in or within 0.09 mm of a pad:', near)
ends = collections.defaultdict(list)
for i, (s, e, l, n, w) in enumerate(segs):
    for p, o in ((s, e), (e, s)): ends[(round(p[0], 2), round(p[1], 2), l)].append((math.atan2(o[1] - p[1], o[0] - p[0]), n, i))
def on_pad(x, y): return any(p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))) for _, p in pads)
def on_via(x, y): return any(math.dist(q, (x, y)) < 0.05 for q, _ in vias)
sharp = tee = loose = 0
for (x, y, l), es in ends.items():
    if on_pad(x, y) or on_via(x, y): continue
    if len(es) == 1:
        zone = any(z.GetNetname() == es[0][1] and z.GetLayer() == l and z.HitTestFilledArea(l, pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)), 0) for z in b.Zones() if not z.GetIsRuleArea())
        mid = any(j != es[0][2] and segs[j][2] == l and segs[j][3] == es[0][1] and abs(math.dist(segs[j][0], (x, y)) + math.dist(segs[j][1], (x, y)) - math.dist(segs[j][0], segs[j][1])) < 0.01 for j in range(len(segs)))
        if mid: tee += 1; print('  T at', x, y, es[0][1])
        elif not zone: loose += 1; print('  loose end', x, y, es[0][1])
    elif len(es) > 2: tee += 1; print('  junction', x, y, es[0][1])
    else:
        d = abs(es[0][0] - es[1][0]); d = min(d, 2 * math.pi - d)
        if d < math.radians(134): sharp += 1; print('  corner', x, y, es[0][1], round(math.degrees(d)))
print('corners sharper than 45 degrees:', sharp, ' junctions mid-track:', tee, ' loose ends:', loose)
gnd = [q for q, n in vias if n == 'GND'] + [xy(p.GetPosition()) for _, p in pads if p.GetNetname() == 'GND' and p.GetDrillSize().x]
PLANE = ('GND', '+3V3', '+1V1', 'VBUS', 'VIN', '/VBUS2')
sig = [(q, n) for q, n in vias if n not in PLANE]; lone = [(n, q) for q, n in sig if min(math.dist(q, g) for g in gnd) > 1.0]
print('signal vias', len(sig), 'without a GND via within 1 mm:', len(lone), *lone)
for name, (x0, y0, x1, y1) in (('J1', (100, 119.4, 105.2, 128.6)), ('J2', (141.4, 100, 150.6, 104.2))):
    hit = {n for s, e, l, n, w in segs if l == pcbnew.F_Cu and any(x0 < s[0] + (e[0] - s[0]) * k / 20 < x1 and y0 < s[1] + (e[1] - s[1]) * k / 20 < y1 for k in range(21))}
    print('tracks on F.Cu under', name, 'shell:', sorted(hit) or 'none')
