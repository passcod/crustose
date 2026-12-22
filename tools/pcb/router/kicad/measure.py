"""A finished board's copper as a bitmap, for `router measure`: what KiCad filled, not what the router meant.
Works on any board with the same parts, routed by hand or not. measure.py board.kicad_pcb board.json fill.txt"""
import sys, pcbnew
from common import *
b = pcbnew.LoadBoard(sys.argv[1]); c = Conf(sys.argv[2], b); H = 0.25
bb = b.GetBoardEdgesBoundingBox(); x0, y0 = round(T(bb.GetLeft()), 1), round(T(bb.GetTop()), 1)
nx, ny = int(T(bb.GetWidth()) / H) + 1, int(T(bb.GetHeight()) / H) + 1
nets = sorted({p.GetNetname() for f in b.GetFootprints() for p in f.Pads()} - {''}); L = {n: chr(65 + i) for i, n in enumerate(nets)}
cu = {l: [['.'] * nx for _ in range(ny)] for l in LAY}
def paint(ps, layer, net):
    """Every cell whose middle is inside."""
    for i in range(ps.OutlineCount()):
        loops = [chain(ps.Outline(i))] + [chain(ps.Hole(i, k)) for k in range(ps.HoleCount(i))]; rows = {}
        for q in loops:
            for (xa, ya), (xb, yb) in zip(q, q[1:] + q[:1]):
                if ya == yb: continue
                lo, hi = min(ya, yb), max(ya, yb)
                for r in range(max(0, int((lo - y0) / H)), min(ny, int((hi - y0) / H) + 2)):
                    y = y0 + r * H + 1e-7
                    if lo <= y < hi: rows.setdefault(r, []).append(xa + (xb - xa) * (y - ya) / (yb - ya))
        for r, xs in rows.items():
            xs.sort()
            for a, z in zip(xs[::2], xs[1::2]):
                for k in range(max(0, int((a - x0) / H)), min(nx, int((z - x0) / H) + 2)):
                    if a <= x0 + k * H <= z: cu[layer][r][k] = L[net]
def shape(i, l): ps = pcbnew.SHAPE_POLY_SET(); i.TransformShapeToPolygon(ps, l, 0, MM(0.005), pcbnew.ERROR_INSIDE); return ps
vias = []; tap = {}
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in LAY:
        if z.IsOnLayer(l): paint(z.GetFilledPolysList(l), l, z.GetNetname())
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': vias.append((t.GetNetname(), xy(t.GetPosition()), T(t.GetDrillValue())))
    for l in LAY:
        if t.IsOnLayer(l): paint(shape(t, l), l, t.GetNetname())
for f in footprints(b):
    for p in f.Pads():
        if not p.GetNetname(): continue
        if p.GetDrillSize().x: vias.append((p.GetNetname(), xy(p.GetPosition()), T(p.GetDrillSize().x)))
        for l in LAY:
            if p.IsOnLayer(l): paint(shape(p, l), l, p.GetNetname())
    for t, force in taps(f).items(): tap[f'{f.GetReference()}.{force.GetNumber()}'] = xy(next(p for p in f.Pads() if p.GetNumber() == t).GetPosition())
def spot(n):
    """The cells of a pad or contact, on each layer that it is on."""
    net, _ = c.place(n)
    if n in c.contacts: q = rect(*c.contacts[n]['rect']); ls = list(LAY)
    else: p = c.pad(n); ls = [l for l in LAY if p.IsOnLayer(l)]; q = poly(p, ls[0])
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline(); [ps.Append(MM(x), MM(y)) for x, y in q]
    k = [(l, r, i) for l in ls for r in range(ny) for i in range(nx) if cu[l][r][i] == L[net] and ps.Contains(V(x0 + i * H, y0 + r * H))]
    return net, [r * nx + i + (0 if l == pcbnew.F_Cu else nx * ny) for l, r, i in k]
out = [f'GRID {nx} {ny} {x0} {y0} {H}'] + ['F ' + ''.join(r) for r in cu[pcbnew.F_Cu]] + ['B ' + ''.join(r) for r in cu[pcbnew.B_Cu]]
out += [f'VIA {L[n]} {p[0]:.3f} {p[1]:.3f} {d}' for n, p, d in vias]
for fl in c.flows:
    a, z = fl['from'], fl['to']
    if a in tap: a, z = z, a
    (net, i), (_, o) = spot(a), spot(z); t = '-'
    if z in tap:   # the force pad's cells nearest to where the tap comes off
        q = tap[z]; near = sorted(o, key=lambda k: math.dist(q, (x0 + k % (nx * ny) % nx * H, y0 + k % (nx * ny) // nx * H)))[:4]; t = ','.join(map(str, near))
    out.append(f"R {L[net]} {(a + '>' + z).replace(' ', '_')} {','.join(map(str, i))} {','.join(map(str, o))} {t} {fl.get('limit', '-')}")
open(sys.argv[3], 'w').write('\n'.join(out) + '\n')
