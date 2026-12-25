"""Assembly drawing (F.Fab): every part's reference and value, with nothing overlapping.
References go inside the part's outline. Values go inside too where there is room, else right beside it. Parts on a
board edge have theirs outside the board, pointing at them: horizontal off the short edges, vertical off the long ones."""
import math, pcbnew
mm, T = pcbnew.FromMM, pcbnew.ToMM
P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
EDGE = 1.5      # a part whose outline comes this close to a board edge counts as being on it
GAP = 0.12      # least space around a text
SMALL = 0.5     # text beside small parts

def polybox(item, layer):
    ps = pcbnew.SHAPE_POLY_SET(); item.TransformShapeToPolygon(ps, layer, 0, mm(0.01), pcbnew.ERROR_OUTSIDE); return box(ps.BBox()), ps
def box(r): return T(r.GetLeft()), T(r.GetTop()), T(r.GetRight()), T(r.GetBottom())
def hull(bs): return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)
def hits(a, c, m=0.0): return a[0] - m < c[2] and c[0] - m < a[2] and a[1] - m < c[3] and c[1] - m < a[3]
def gap(a, c): return math.hypot(max(a[0] - c[2], c[0] - a[2], 0), max(a[1] - c[3], c[1] - a[3], 0))
def outline(ps):   # points every 0.1 mm along a shape's outline
    out = []
    for i in range(ps.OutlineCount()):
        for o in [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]:
            n = o.PointCount(); q = [(T(o.CPoint(k).x), T(o.CPoint(k).y)) for k in range(n)]
            for (xa, ya), (xb, yb) in zip(q, q[1:] + q[:1]):
                m = max(1, math.ceil(math.hypot(xb - xa, yb - ya) / 0.1))
                out += [(xa + (xb - xa) * k / m, ya + (yb - ya) * k / m) for k in range(m)]
    return out

def fab(b):
    F = pcbnew.F_Fab; edge = box(b.GetBoardEdgesBoundingBox()); X0, Y0, X1, Y1 = edge
    body, solid, ink, texts = {}, {}, [], []          # per part: outline box, filled boxes; drawn points; placed texts
    for d in b.Drawings():
        if d.GetLayer() == pcbnew.Edge_Cuts: ink += outline(polybox(d, pcbnew.Edge_Cuts)[1])
    parts = sorted(b.GetFootprints(), key=lambda f: f.GetReference()); label = {}
    for f in parts:
        ref = f.GetReference(); bs = []; f.Value().SetVisible(False); f.Value().SetLayer(F)
        for g in f.GraphicalItems():
            if g.GetLayer() != F: continue
            if g.GetClass() == 'PCB_TEXT':
                if '${REFERENCE}' in g.GetText():
                    if ref in label: g.SetVisible(False); g.SetLayer(pcbnew.User_1)
                    label[ref] = label.get(ref, g)
                else: texts.append((ref, polybox(g, F)[0]))      # "opening" on the ports
            else: r, ps = polybox(g, F); bs.append(r); ink += outline(ps)
        for p in f.Pads():
            d = p.GetDrillSize(); q = p.GetPosition()
            if not d.x: continue
            r = p.GetBoundingBox(); w, h = (T(d.x), T(d.y)) if abs(math.sin(p.GetOrientation().AsRadians())) < 0.5 else (T(d.y), T(d.x))
            solid.setdefault('hole', []).append((T(q.x) - w / 2, T(q.y) - h / 2, T(q.x) + w / 2, T(q.y) + h / 2))
        if not bs:                                  # test points have no outline: draw one
            bs = [box(p.GetBoundingBox()) for p in f.Pads()]; c = hull(bs)
            o = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_CIRCLE); o.SetLayer(F); o.SetWidth(mm(0.1)); o.SetCenter(P((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)); o.SetRadius(mm(max(0.95, (c[2] - c[0]) / 2))); b.Add(o)
            q, ps = polybox(o, F); bs = [q]; ink += outline(ps)
        body[ref] = hull(bs)
        if ref == 'BT1':                            # a cross: its housing, and the contact tabs either side
            h = f.GetCourtyard(pcbnew.F_CrtYd).Outline(0); ys = sorted({round(T(h.CPoint(i).y), 2) for i in range(h.PointCount())}); xs = sorted({round(T(h.CPoint(i).x), 2) for i in range(h.PointCount())})
            solid[ref] = [(xs[0], ys[1], xs[-1], ys[-2]), (xs[1], ys[0], xs[-2], ys[-1])]
        else: solid[ref] = [body[ref]]
        if ref not in label:
            t = pcbnew.PCB_TEXT(f); t.SetText('${REFERENCE}'); t.SetLayer(F); f.Add(t); label[ref] = t
    grid = {}                                       # drawn points by 1 mm cell
    for x, y in ink: grid.setdefault((int(x), int(y)), []).append((x, y))
    def clear(r, ref, inside_ok, off=False):
        if not off and (r[0] < X0 + 0.2 or r[1] < Y0 + 0.2 or r[2] > X1 - 0.2 or r[3] > Y1 - 0.2): return False
        if any(hits(r, h, GAP) for h in solid.get('hole', [])) or any(hits(r, t, GAP) for _, t in texts): return False
        for o, bs in solid.items():
            if o != 'hole' and not (o == ref and inside_ok) and any(hits(r, s, GAP) for s in bs): return False
        m = 0.06 if inside_ok else GAP
        return not any(r[0] - m < x < r[2] + m and r[1] - m < y < r[3] + m
                       for i in range(int(r[0] - m), int(r[2] + m) + 1) for j in range(int(r[1] - m), int(r[3] + m) + 1) for x, y in grid.get((i, j), ()))
    def shape(t, size, ang):                        # set size and angle; the ink's box with the text at the origin
        t.SetTextSize(P(size, size)); t.SetTextThickness(mm(max(0.04, size * 0.13))); t.SetKeepUpright(True); t.SetVisible(True); t.SetItalic(False)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetTextAngleDegrees(ang); t.SetPosition(P(0, 0)); return polybox(t, F)[0]
    def put(t, ref, z, x, y): t.SetPosition(P(x, y)); r = (z[0] + x, z[1] + y, z[2] + x, z[3] + y); texts.append((ref, r)); return r
    def within(t, ref, sizes, spots, angs):         # inside the outline
        c = body[ref]; w, h = c[2] - c[0], c[3] - c[1]
        for s in sizes:
            for a in angs:
                z = shape(t, s, a); tw, th = z[2] - z[0], z[3] - z[1]
                if tw > w - 0.16 or th > h - 0.16: continue
                for u, v in spots:
                    x = (c[0] + c[2]) / 2 + u * (w - tw) / 2 - (z[0] + z[2]) / 2; y = (c[1] + c[3]) / 2 + v * (h - th) / 2 - (z[1] + z[3]) / 2
                    if clear((z[0] + x, z[1] + y, z[2] + x, z[3] + y), ref, True): return put(t, ref, z, x, y)
    def beside(t, ref, sizes, angs, reach=2.0):     # outside the outline, on the board, nearer to its own part than to any other
        c = body[ref]; best = None; flat = c[2] - c[0] >= c[3] - c[1]
        anchors = [(c, 0)] + [(q, 0.25) for o, q in texts if o == ref and gap(q, c) > 0]     # or in line with its own reference
        for si, s in enumerate(sizes):
            for ai, a in enumerate(angs):
                z = shape(t, s, a); tw, th = (z[2] - z[0]) / 2, (z[3] - z[1]) / 2; ox, oy = (z[0] + z[2]) / 2, (z[1] + z[3]) / 2
                for q, extra in anchors:
                    cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; w, h = (q[2] - q[0]) / 2, (q[3] - q[1]) / 2
                    for i in range(int((reach - 0.15) / 0.1)):
                        g = 0.15 + 0.1 * i + (0.1 if extra else 0)
                        for k in range(-12, 13) if not extra else (0,):
                            e = k / 12
                            for x, y, ends in ((cx - w - g - tw, cy + e * (h + th), 1), (cx + w + g + tw, cy + e * (h + th), 1), (cx + e * (w + tw), cy - h - g - th, 0), (cx + e * (w + tw), cy + h + g + th, 0)):
                                if extra and ends != (a == 0): continue
                                r = (x - tw, y - th, x + tw, y + th); cost = g + 0.5 * abs(e) + 0.35 * ai + 0.8 * si + extra + (0.3 if ends != flat and not extra else 0)
                                if best and cost >= best[0]: continue
                                if not clear(r, ref, False): continue
                                own = gap(r, q)
                                if any(gap(r, v) < own + 0.08 for o, vs in solid.items() if o not in (ref, 'hole') for v in vs): continue
                                best = cost, s, a, x - ox, y - oy
        if best: _, s, a, x, y = best; return put(t, ref, shape(t, s, a), x, y)
    out = {}
    def outward(t, ref, side, size=0.9, first=None): # off the board, in line with the part; next to what is already there
        if first and side == 'L': outward(first, ref, side)     # so that it still reads reference, then value
        c = body[ref]; ang = 0 if side in 'LR' else 90; z = shape(t, size, ang); g = 0.9 if ref in out else 0.5
        far = out.get(ref, {'L': min(c[0], X0), 'R': max(c[2], X1), 'T': min(c[1], Y0), 'B': max(c[3], Y1)}[side])
        cx, cy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
        for k in range(60):                         # slides along the edge if a neighbour's text is in the way
            e = (k + 1) // 2 * 0.1 * (-1) ** k
            x, y = {'L': (far - g - z[2], cy + e - (z[1] + z[3]) / 2), 'R': (far + g - z[0], cy + e - (z[1] + z[3]) / 2),
                    'T': (cx + e - (z[0] + z[2]) / 2, far - g - z[3]), 'B': (cx + e - (z[0] + z[2]) / 2, far + g - z[1])}[side]
            r = (z[0] + x, z[1] + y, z[2] + x, z[3] + y)
            if clear(r, ref, False, True): out[ref] = {'L': r[0], 'R': r[2], 'T': r[1], 'B': r[3]}[side]; return put(t, ref, z, x, y)
    def side(ref):
        c = body[ref]
        if ref.startswith(('BT', 'H', 'TH', 'TP')): return None
        d = sorted(((c[0] - X0, 'L'), (X1 - c[2], 'R'), (c[1] - Y0, 'T'), (Y1 - c[3], 'B')))[0]
        return d[1] if d[0] < EDGE else None
    area = lambda r: (body[r][2] - body[r][0]) * (body[r][3] - body[r][1]); byref = {f.GetReference(): f for f in parts}
    CENTRE = [(0, 0)] + [(u / 5, v / 5) for u, v in sorted(((u, v) for u in range(-5, 6) for v in range(-5, 6)), key=lambda q: q[0] ** 2 + q[1] ** 2)]
    named = lambda ref: byref[ref].Value().GetText() not in ('', '~') and not ref.startswith(('H', 'TH'))
    base = list(texts); notes = {}
    for ref, f in byref.items():                    # parts left off the board say so
        if f.IsDNP() and side(ref):
            t = notes[ref] = pcbnew.PCB_TEXT(b); t.SetText('(not fitted)'); t.SetLayer(F); b.Add(t)
    def angles(ref): c = body[ref]; return (90, 0) if c[3] - c[1] > (c[2] - c[0]) * 1.2 else (0, 90)
    def reference(ref):
        c = body[ref]; w, h = c[2] - c[0], c[3] - c[1]; t = label[ref]; s = min(1.0, min(w, h) * 0.7)
        # a chip whose value fits as well: reference in the upper half, value in the lower half
        if named(ref) and not side(ref) and min(w, h) > 2.2:
            v = byref[ref].Value(); n = len(texts)
            if within(t, ref, [min(1.2, s)], [(0, -0.45)], (0,)) and within(v, ref, [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.42], [(0, 0.45)], (0,)): return True
            del texts[n:]; v.SetVisible(False)
        return (within(t, ref, [s * k for k in (1, 0.9, 0.8, 0.7, 0.6, 0.5) if s * k >= 0.42], CENTRE, angles(ref))
                or (side(ref) and outward(t, ref, side(ref), first=byref[ref].Value()))
                or beside(t, ref, [SMALL, 0.42] if area(ref) < 3 else [0.7, 0.6, SMALL], angles(ref)))
    def value(ref):
        v = byref[ref].Value()
        if not named(ref) or v.IsVisible(): return True
        if side(ref): return outward(v, ref, side(ref))
        return beside(v, ref, [SMALL, 0.42] if area(ref) < 3 else [0.7, 0.6, SMALL, 0.42], angles(ref))
    def attempt(first):                             # parts in `first` get both texts before anyone else gets any
        texts[:] = base; out.clear(); miss = []
        for ref in byref: label[ref].SetVisible(False); byref[ref].Value().SetVisible(False)
        rest = sorted((r for r in byref if r not in first), key=lambda r: (area(r), r))
        def do(what, ref, t):
            if not what(ref): miss.append(ref); t.SetVisible(False)
        for ref in first: do(reference, ref, label[ref]); do(value, ref, byref[ref].Value())
        for ref in rest: do(reference, ref, label[ref])
        for ref in rest: do(value, ref, byref[ref].Value())
        for ref, t in notes.items(): outward(t, ref, side(ref))
        return miss
    first = []; best = None
    for _ in range(8):                              # whoever found no room goes first next time
        miss = attempt(first)
        if best is None or len(miss) < len(best[0]): best = miss, list(first)
        if not miss: break
        first = list(dict.fromkeys(miss + first))
    if miss and best[1] != first: miss = attempt(best[1])
    # check the result from the board itself, not from the bookkeeping above
    seen = []
    for f in parts: seen += [(f.GetReference() + ' ' + t.GetShownText(True), polybox(t, F)[0]) for t in list(f.GraphicalItems()) + [f.Value()] if isinstance(t, pcbnew.EDA_TEXT) and t.IsVisible() and t.GetLayer() == F]
    seen += [(t.GetText(), polybox(t, F)[0]) for t in b.Drawings() if t.GetClass() == 'PCB_TEXT' and t.GetLayer() == F]
    clash = [(m, n) for i, (m, x) in enumerate(seen) for n, y in seen[:i] if hits(x, y)]
    print('fab texts:', len(seen), 'shown,', len(clash), 'overlapping', clash or '', '; no room:', ', '.join(miss) or 'none')
