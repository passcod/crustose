"""Describe any placed two-layer board for the router. Rules, outline, net classes and net ties come from the board;
which nets are poured, their currents, and bare contact areas come from board.json (see ../README.md).
export.py placed.kicad_pcb board.json problem.txt"""
import sys, pcbnew
from common import *
b = pcbnew.LoadBoard(sys.argv[1]); c = Conf(sys.argv[2], b); out = []
names = sorted(n.GetNetname() for n in b.GetNetInfo().NetsByNetcode().values() if n.GetNetname())
NUM = {n: i + 1 for i, n in enumerate(names)}
num = lambda item: NUM.get(item.GetNetname(), 0)
assert b.GetCopperLayerCount() == 2, 'two-layer boards only'
ds = b.GetDesignSettings(); cls = {n: b.FindNet(n).GetNetClassSlow() for n in names}
clr = max(max(T(k.GetClearance()) for k in cls.values()), T(ds.m_MinClearance))
via, drill = max(T(k.GetViaDiameter()) for k in cls.values()), max(T(k.GetViaDrill()) for k in cls.values())
edge = T(ds.m_CopperEdgeClearance)
rules = {'clearance': clr + 0.02, 'via': via / 2, 'drill': drill, 'hole': T(ds.m_HoleToHoleMin) + drill, 'via_pad': via / 2 + 0.12,   # 0.02: the grid's steps cut round corners
         'npth': max(clr, T(ds.m_HoleClearance)) + 0.02, 'edge_f': edge + 0.02, 'edge_b': edge + 0.02, 'pour': c.zone.get('clearance', clr), 'pair': 0, 'margin': 40} | c.rules
rules['pour'] = max(rules['pour'], clr)
out += [f'RULE {k} {v}' for k, v in rules.items()]
ps = pcbnew.SHAPE_POLY_SET(); assert b.GetBoardPolygonOutlines(ps, False) and ps.OutlineCount() == 1, 'one closed outline'
rim = chain(ps.Outline(0)); xs, ys = zip(*rim)
out.append(f'BOARD {min(xs):.3f} {min(ys):.3f} {max(xs):.3f} {max(ys):.3f} {NUM.get("GND", 0)}'); out.append(f'OUTLINE {fmt(rim)}')
out += [f'CUT {fmt(chain(ps.Hole(0, i)))}' for i in range(ps.HoleCount(0))]
out += [f"AREA {NUM[n]} {k.get('sides', 'FB')}" for n, k in c.pours.items()]
if c.style.get('straight') is not None: out.append(f"STRAIGHT {c.style['straight']}")
if m := c.style.get('mirror'): out.append(f"MIRROR {m['x']} {' '.join(str(NUM[n]) for p in m['swap'] for n in p)}")
def far_end(p, force, r):
    """Where a track leaves a tap: at the end that is away from its force pad, which it overlaps."""
    (x, y), (fx, fy), k = xy(p.GetPosition()), xy(force.GetPosition()), p.GetBoundingBox()
    if abs(x - fx) > abs(y - fy): return ((T(k.GetRight()) - r, y) if x > fx else (T(k.GetLeft()) + r, y))
    return ((x, T(k.GetBottom()) - r) if y > fy else (x, T(k.GetTop()) + r))
ends = {}   # net -> [(what, layers, points)] for the nets joined by tracks
for f in footprints(b):
    tie = taps(f)
    for p in pads(f):
        d = max(T(p.GetDrillSize().x), T(p.GetDrillSize().y)); q = xy(p.GetPosition()); n = p.GetNetname(); npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        layers = 'FB' if d else on(p)
        if not layers: continue
        kind = 'NPTH' if npth else 'TAP' if p.GetNumber() in tie else 'PAD'
        out.append(f"{kind} {num(p)} {layers} {'th' if d else 'smd'} {fmt(poly(p, CU[layers[0]]))}")
        if d: out.append(f'HOLE {q[0]:.4f} {q[1]:.4f} {d:.3f}')
        if npth or not n: continue
        if kind == 'TAP': q = far_end(p, tie[p.GetNumber()], T(cls[n].GetTrackWidth()) / 2)
        if n not in c.pours: ends.setdefault(n, []).append((f'{f.GetReference()}.{p.GetNumber()}', layers, [q]))
        elif kind == 'TAP': ends.setdefault(n, []).insert(0, (f'{f.GetReference()}.{p.GetNumber()}', layers, [q]))
    if tie:   # between the force pads: only the taps' tracks, so that a pour meets a force pad from outside
        a, z = [k.GetBoundingBox() for k in {k.GetNumber(): k for k in tie.values()}.values()]
        bb = [(T(k.GetLeft()), T(k.GetTop()), T(k.GetRight()), T(k.GetBottom())) for k in (a, z)]
        bb.sort(); (ax0, ay0, ax1, ay1), (bx0, by0, bx1, by1) = bb
        gap = (ax1, min(ay0, by0), bx0, max(ay1, by1)) if bx0 > ax1 else (min(ax0, bx0), min(ay1, by1), max(ax1, bx1), max(ay0, by0))
        out.append(f'NOPOUR {on(next(iter(tie.values())))} {fmt(rect(*gap))}'); out.append(f'NOVIA {fmt(rect(*gap))}')
for name, k in c.contacts.items():
    x0, y0, x1, y1 = k['rect']; out.append(f"CONTACT {NUM[k['net']]} FB {fmt(rect(x0, y0, x1, y1))}")
    if g := k.get('clear'): out.append(f"HEAD {NUM[k['net']]} FB {fmt(rect(x0 - g, y0 - g, x1 + g, y1 + g))}")
    if k['net'] not in c.pours: ends.setdefault(k['net'], []).append((name, 'FB', [(x0 + 1 + i, y0 + 1 + j) for i in range(int(x1 - x0 - 1)) for j in range(int(y1 - y0 - 1))]))
for name, r in c.clear.items():   # nuts, washers and lugs: nothing of another net under them, on either side
    p = c.pad(name); out.append(f'HEAD {num(p)} FB {fmt(disc(*xy(p.GetPosition()), r))}')
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)   # no vias through writing
def box(i): k = i.GetBoundingBox(); return f'NOVIA {fmt(rect(T(k.GetLeft()), T(k.GetTop()), T(k.GetRight()), T(k.GetBottom())))}'
art = [d for d in b.GetDrawings() if d.GetLayer() in SILK] + [t for f in footprints(b) for t in f.GetFields() if t.IsVisible() and t.GetLayer() in SILK] + [t for f in footprints(b) for t in f.GraphicalItems() if t.GetClass() == 'PCB_TEXT' and t.GetLayer() in SILK]
out += sorted(box(d) for d in art)
for f in c.flows:
    (n, p), (m, q) = c.place(f['from']), c.place(f['to']); assert n == m, f
    out.append(f"FLOW {NUM[n]} {f['amps']} {f.get('weight', 1)} {fmt([p, q])}")
for n, es in sorted(ends.items()):
    if n in c.pours:   # a sense tap: by track to the net's pour
        for e in es: out.append(f'NET {NUM[n]} {T(cls[n].GetTrackWidth())} {n}'); out.append(f'T 0 {e[1]} {fmt(e[2])}'); out.append('LAND 1')
    elif len(es) > 1:
        out.append(f'NET {NUM[n]} {T(cls[n].GetTrackWidth())} {n}')
        for i, e in enumerate(es): out += [f'T {i} {e[1]} {fmt([p])}' for p in e[2]]
out += [f'# {i} {n}' for n, i in NUM.items()]
open(sys.argv[3], 'w').write('\n'.join(out) + '\n'); print('problem', len(out))
