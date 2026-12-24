import pcbnew, os
DEBUG = os.environ.get('SILKDBG')
def bb(x0, y0, x1, y1): return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
def ov(a, c, m=0.0): return not (a[2] + m <= c[0] or c[2] + m <= a[0] or a[3] + m <= c[1] or c[3] + m <= a[1])
def R(box): return bb(pcbnew.ToMM(box.GetLeft()), pcbnew.ToMM(box.GetTop()), pcbnew.ToMM(box.GetRight()), pcbnew.ToMM(box.GetBottom()))
def bdist(a, c):
    return ((max(a[0] - c[2], c[0] - a[2], 0)) ** 2 + (max(a[1] - c[3], c[1] - a[3], 0)) ** 2) ** 0.5
def fix(b):
    """Silk references: only chips (U, Q) and test points. Each sits right beside its own part, at the
    pin-1 corner where it fits, and never nearer to another part than to its own."""
    mm = pcbnew.FromMM
    edge = R(b.GetBoardEdgesBoundingBox())
    obst = []  # pads (any copper side seen on top) and holes, plus footprint silk
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(pcbnew.F_Cu) or p.GetDrillSize().x > 0: obst.append(R(p.GetBoundingBox()))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() != 'PCB_TEXT': obst.append(R(g.GetBoundingBox()))
    crt = {}
    for f in b.GetFootprints():
        c = f.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount() and not f.GetReference().startswith(('H', 'TH')): crt[f.GetReference()] = R(c.BBox())
    texts = [tbox(d) for d in b.Drawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS]; hidden = []
    KEEP = ('U', 'Q', 'TP')   # ports, buttons and LEDs get plain-language labels instead (labels())
    for f in b.GetFootprints():
        if f.GetReference().rstrip('0123456789') not in KEEP: f.Reference().SetVisible(False)
    fps = sorted((f for f in b.GetFootprints() if f.Reference().IsVisible()), key=lambda f: -pcbnew.ToMM(f.GetBoundingBox(False).GetWidth()))
    for f in fps:
        r = f.Reference(); ref = f.GetReference(); cb = crt[ref]
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        p1 = [p for p in f.Pads() if p.GetNumber() == '1']
        sx, sy = (1, 1) if not p1 else (-1 if pcbnew.ToMM(p1[0].GetPosition().x) < cx else 1, -1 if pcbnew.ToMM(p1[0].GetPosition().y) < cy else 1)
        r.SetTextAngleDegrees(0); r.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); r.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        r.SetPosition(pcbnew.VECTOR2I(0, 0)); t0 = R(r.GetBoundingBox()); hw, hh = (t0[2] - t0[0]) / 2, (t0[3] - t0[1]) / 2
        w = cb[2] - cb[0]; hgt = cb[3] - cb[1]
        cand = []
        for g in [0.1 * i for i in range(1, 36)]:
            # pin-1 corner first (above/below it, then beside it), then along the sides
            ay = cy + sy * (hgt / 2 + g + hh); ax = cx + sx * (w / 2 + g + hw)
            cand += [(0, g, cx + sx * max(0, w / 2 - hw), ay), (0, g, ax, cy + sy * max(0, hgt / 2 - hh))]
            for k in (0, 0.5, 1, 1.5, 2, 3):
                cand += [(1, g, cx - sx * k, ay), (1, g, cx + sx * k, ay), (2, g, ax, cy - sy * k), (2, g, ax, cy + sy * k),
                         (3, g, cx + sx * k, cy - sy * (hgt / 2 + g + hh)), (3, g, cx - sx * (w / 2 + g + hw), cy + sy * k)]
        cand.sort(key=lambda c: (round(c[1] * 2) / 2, c[0]))   # nearest first; prefer pin 1 within each 0.5 mm band
        best = None
        for _, g, x, y in cand:
            r.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); t = R(r.GetBoundingBox())
            if t[0] < edge[0] + 0.3 or t[1] < edge[1] + 0.3 or t[2] > edge[2] - 0.3 or t[3] > edge[3] - 0.3: continue
            if any(ov(t, o, 0.15) for o in obst) or any(ov(t, o, 0.15) for o in texts):
                if DEBUG == ref: print('blk', round(x, 1), round(y, 1), [tuple(round(v, 1) for v in o) for o in obst + texts if ov(t, o, 0.15)][:2])
                continue
            own = bdist(t, cb)
            if DEBUG == ref: print('amb', round(x, 1), round(y, 1), round(own, 2), [(r2, round(bdist(t, c2), 2)) for r2, c2 in crt.items() if r2 != ref and r2.rstrip('0123456789') not in ('R', 'C') and bdist(t, c2) < own + 0.3])
            # would read as another part's (plain R/C carry no reference, so they cannot be confused with it)
            if any(bdist(t, c2) < own + 0.1 for r2, c2 in crt.items() if r2 != ref and r2.rstrip('0123456789') in KEEP): continue
            best = (x, y, t); break
        if best:
            r.SetPosition(pcbnew.VECTOR2I(mm(best[0]), mm(best[1]))); texts.append(best[2])
        else: r.SetVisible(False); hidden.append(ref)
    print('silk refs hidden (no clear spot):', len(hidden), ' '.join(sorted(hidden)))

def fab(b):
    """Assembly drawing: no values; one reference per part, centred on its body and sized to fit."""
    mm = pcbnew.FromMM; added = 0
    for f in b.GetFootprints():
        f.Value().SetVisible(False)
        if f.Value().GetLayer() != pcbnew.F_Fab: f.Value().SetLayer(pcbnew.F_Fab)
        body = None
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_Fab and g.GetClass() != 'PCB_TEXT':
                r = R(g.GetBoundingBox()); body = r if body is None else bb(min(body[0], r[0]), min(body[1], r[1]), max(body[2], r[2]), max(body[3], r[3]))
        if body is None:
            c = f.GetCourtyard(pcbnew.F_CrtYd)
            body = R(c.BBox()) if c.OutlineCount() else R(f.GetBoundingBox(False))
        w, h = body[2] - body[0], body[3] - body[1]
        txt = [g for g in f.GraphicalItems() if g.GetClass() == 'PCB_TEXT' and g.GetLayer() == pcbnew.F_Fab]
        ref = [t for t in txt if '${REFERENCE}' in t.GetText()]
        for t in txt:
            if t not in ref[:1]: t.SetVisible(False)
        if ref: t = ref[0]
        else:
            t = pcbnew.PCB_TEXT(f); t.SetText('${REFERENCE}'); t.SetLayer(pcbnew.F_Fab); f.Add(t); added += 1
        t.SetVisible(True)
        long_, short = max(w, h), min(w, h)
        n = max(len(f.GetReference()), 2)
        size = max(0.25, min(1.0, short * 0.6, long_ * 0.8 / (n * 0.75)))
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.04, size * 0.15)))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetKeepUpright(True)
        t.SetPosition(pcbnew.VECTOR2I(mm((body[0] + body[2]) / 2), mm((body[1] + body[3]) / 2)))
        t.SetTextAngleDegrees(90 if h > w * 1.2 else 0)
    print('fab refs tidied; added', added)

FRONT = [  # (anchor footprints, label, preferred (x, y, angle) or None to search around the anchors)
    (('J1',), 'USB AUDIO', (104.75, 124.6, 0)),
    (('U7',), 'OPTICAL IN', (114.75, 105.3, 90)),
    (('J2',), 'USB POWER', (151.95, 104.1, 90, 0.8)),   # between the port and the jack
    (('U5', 'J4'), 'AUDIO OUT', (190.4, 113.38, 0)),    # one label for both outputs, between them
    (('SW2',), 'USER', (172.7, 106.7, 0)),
    (('J5',), 'LINE\nPHONES', (162.55, 106.1, 90, 0.8)),
    (('LED1',), 'LOW\nBATT', (165.75, 103.75, 0)),
    (('SW1',), 'BOOT', (122.75, 107.15, 0)),
    (('SW3',), 'RESET', (128.8, 107.15, 0)),
    (('J3',), 'DEBUG', (138.85, 117.37, 0)),
    (('LED2',), '! POLA\nRITY !', (106.7, 132.4, 0)),   # beside the cell-reversed LED: between H1 and the holder body, over the + tab's tracks (checked by hand)
]
PINS = {'/SWCLK': 'CLK', '/SWDIO': 'DIO', '/RUN': 'RUN', '/UART_TX': 'TX', '/UART_RX': 'RX', 'GND': 'GND', '+3V3': '3V3'}
CELL = [('+', 106.6, 143.6), ('-', 194.0, 144.4)]   # big polarity marks just past the holder's pad ends, below them
BACK = [  # (y, size, text), centred on the holder area
    (131.0, 2.5, 'crustose'),
    (134.6, 1.0, 'USB sound card with an optical S/PDIF output.'),
    (136.4, 1.0, 'After a stretch of silence it plays a short, quiet tone'),
    (138.2, 1.0, 'so auto-standby soundbars and speakers stay awake,'),
    (140.0, 1.0, 'even when the computer is off or unplugged.'),
    (141.8, 1.0, 'Takes a protected or unprotected 18650 cell.'),
    (144.6, 1.2, 'github.com/passcod/crustose'),
]
REV = (108.5, 148.2, 'rev A')   # small, in a corner of the back
TALL = ('BT', 'J', 'U5', 'U7', 'SW', 'L')
SHRINK = 0.22  # the knockout outline sits about this far inside the text bounding box
def mktext(b, text, layer, size=1.0, knockout=True, angle=0, h=None):
    mm = pcbnew.FromMM
    t = pcbnew.PCB_TEXT(b); t.SetText(text); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(max(0.15, size * 0.15))); t.SetIsKnockout(knockout)
    t.SetHorizJustify(h or pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(angle)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    return t
def tbox(t):
    r = R(t.GetBoundingBox())
    return (r[0] + SHRINK, r[1] + SHRINK, r[2] - SHRINK, r[3] - SHRINK) if t.IsKnockout() else r
def ink(t):   # plain text: KiCad's box is roomier than the strokes
    r = R(t.GetBoundingBox()); return (r[0] + 0.25, r[1] + 0.25, r[2] - 0.25, r[3] - 0.25)
def labels(b):
    mm = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
    edge = R(b.GetBoardEdgesBoundingBox())
    for refs, _, _ in FRONT:  # the label stands in for the refdes on silk (it stays on F.Fab)
        for ref in refs: b.FindFootprintByReference(ref).Reference().SetVisible(False)
    for ref in ('J3', 'BT1'): b.FindFootprintByReference(ref).Reference().SetVisible(False)   # pin names / big +/- instead
    obst = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(pcbnew.F_Cu) or p.GetDrillSize().x > 0: obst.append(R(p.GetBoundingBox()))
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() != 'PCB_TEXT': obst.append(R(g.GetBoundingBox()))
        if f.GetReference().startswith(TALL):   # tall bodies would hide a label: keep clear of the body (F.Fab outline)
            fab = [R(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and g.GetClass() != 'PCB_TEXT']
            if fab: obst.append((min(r[0] for r in fab), min(r[1] for r in fab), max(r[2] for r in fab), max(r[3] for r in fab)))
            else:
                c = f.GetCourtyard(pcbnew.F_CrtYd)
                if c.OutlineCount(): obst.append(R(c.BBox()))
    vias = [R(t.GetBoundingBox()) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']   # tented, but text reads better beside them
    def inb(r): return r[0] >= edge[0] + 0.5 and r[1] >= edge[1] + 0.5 and r[2] <= edge[2] - 0.5 and r[3] <= edge[3] - 0.5
    def free(r, on_vias=False): return inb(r) and not any(ov(r, o, 0.15) for o in obst) and (on_vias or not any(ov(r, o) for o in vias))
    def crt(ref):
        f = b.FindFootprintByReference(ref); c = f.GetCourtyard(pcbnew.F_CrtYd)
        return R(c.BBox()) if c.OutlineCount() else R(f.GetBoundingBox(False))
    miss = []
    # debug header: a name beside each pin, on the left where there is room
    j3 = b.FindFootprintByReference('J3')
    for p in j3.Pads():
        x, y = pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
        t = mktext(b, PINS[p.GetNetname()], pcbnew.F_SilkS, knockout=False); t.SetPosition(P(0, 0)); r = ink(t); hw = (r[2] - r[0]) / 2
        for ok_via, dx, dy in [(v, k * (1.56 + hw + 0.05 * i), -0.05 * j) for k in (-1, 1) for v in (False, True) for j in range(4) for i in range(8)]:
            t.SetPosition(P(x + dx, y + dy))
            if free(ink(t), ok_via): break
            if DEBUG == t.GetText(): print(dx, dy, ink(t), [o for o in obst if ov(ink(t), o, 0.15)])
        else:   # no room for it level: on its side, close to the pin
            t.SetTextAngleDegrees(90); t.SetPosition(P(x - 2.0, y - 0.35))
            if not free(ink(t), True): miss.append(t.GetText())
        obst.append(ink(t)); b.Add(t)
    for refs, text, how in FRONT:
        bs = [crt(r) for r in refs]
        cb = (min(x[0] for x in bs), min(x[1] for x in bs), max(x[2] for x in bs), max(x[3] for x in bs))
        cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
        t = mktext(b, text, pcbnew.F_SilkS, size=how[3] if isinstance(how, tuple) and len(how) > 3 else 1.0)
        t.SetPosition(P(0, 0)); w0 = tbox(t); hw, hh = (w0[2] - w0[0]) / 2, (w0[3] - w0[1]) / 2
        cand = []
        if isinstance(how, tuple):   # fixed by hand
            t.SetTextAngleDegrees(how[2]); t.SetPosition(P(how[0], how[1])); obst.append(tbox(t)); b.Add(t); continue
        if how == 'right-top':     # horizontal, just right of the anchor, as near the top edge as fits
            cand = [(cb[2] + 0.3 + hw + k * 0.2, edge[1] + 0.5 + hh + j * 0.1, 0) for j in range(30) for k in range(10)]
        for d in [0.1 * i for i in range(50)]:   # gap from the anchors' courtyard to the label's edge
            for k in (0, -1, 1, -2, 2, -3, 3, -4, 4, -6, 6):
                cand += [(cx + k, cb[1] - d - hh, 0), (cx + k, cb[3] + d + hh, 0), (cb[0] - d - hh, cy + k, 90), (cb[2] + d + hh, cy + k, 90),
                         (cb[2] + d + hw, cy + k * 0.25, 0), (cb[0] - d - hw, cy + k * 0.25, 0)]
        ring = cand[-50 * 11 * 6:]; cand += ring   # tried twice, see below
        nfix = len(cand) - 2 * len(ring)   # hand-ordered candidates come first; the generic ring after them
        best = None
        for i, (x, y, a) in enumerate(cand):
            if best and (best[0] < 0 or i == len(cand) - len(ring)): break   # a hand-ordered spot, or one clear of vias
            t.SetTextAngleDegrees(a); t.SetPosition(P(x, y)); r = tbox(t)
            if not free(r, i >= len(cand) - len(ring)): continue   # second time round, over tented vias if need be
            key = -1 if i < nfix else bdist(r, cb)   # generic ring: the free spot nearest the part wins
            if best is None or key < best[0]: best = (key, x, y, a)
            if i < nfix: break
        if best:
            _, x, y, a = best; t.SetTextAngleDegrees(a); t.SetPosition(P(x, y)); obst.append(tbox(t)); b.Add(t)
        else: miss.append(text)
    for s_, x, y in CELL:
        t = mktext(b, s_, pcbnew.F_SilkS, size=3.0, knockout=False); t.SetTextThickness(mm(0.5)); t.SetPosition(P(x, y)); b.Add(t)
    cx = (edge[0] + edge[2]) / 2
    for y, size, text in BACK:
        t = mktext(b, text, pcbnew.B_SilkS, size=size, knockout=False); t.SetPosition(P(cx, y)); b.Add(t)
    t = mktext(b, REV[2], pcbnew.B_SilkS, knockout=False); t.SetPosition(P(REV[0], REV[1])); b.Add(t)
    print('silk labels:', 'all placed' if not miss else 'NO ROOM: ' + ', '.join(miss))
