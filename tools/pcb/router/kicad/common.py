"""Shared by export.py, apply.py and measure.py: a board, and the board.json that says what KiCad can't."""
import json, math, pcbnew
T, MM = pcbnew.ToMM, pcbnew.FromMM
LAY = {pcbnew.F_Cu: 'F', pcbnew.B_Cu: 'B'}
CU = {v: k for k, v in LAY.items()}
def xy(p): return T(p.x), T(p.y)
def V(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
def fmt(pts): return ' '.join(f'{x:.4f} {y:.4f}' for x, y in pts)
def chain(o): return [xy(o.CPoint(i)) for i in range(o.PointCount())]
def poly(item, layer, grow=0.0):
    ps = pcbnew.SHAPE_POLY_SET(); item.TransformShapeToPolygon(ps, layer, MM(grow), MM(0.005), pcbnew.ERROR_OUTSIDE)
    return chain(ps.Outline(0)) if ps.OutlineCount() else []
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def disc(x, y, r): return [(x + r * math.cos(a * math.pi / 24), y + r * math.sin(a * math.pi / 24)) for a in range(48)]
def on(pad): return ''.join(n for l, n in LAY.items() if pad.IsOnLayer(l))
def area(p): return p.GetSize().x * p.GetSize().y
def footprints(b): return sorted(b.GetFootprints(), key=lambda f: f.GetReference())
# KiCad lists things in the order of their random UUIDs: sort, so that the same board gives the same routes
def pads(f): return sorted(f.Pads(), key=lambda p: (p.GetNumber(), xy(p.GetPosition())))
def taps(f):
    """A net tie's sense pads, each with the force pad that it hangs on: {tap: force}."""
    if not f.IsNetTie(): return {}
    out = {}
    for p in f.Pads():
        big = max(f.GetNetTiePads(p), key=area, default=p)
        if big.GetNumber() != p.GetNumber() and big.GetNetname() != p.GetNetname(): out[p.GetNumber()] = big
    return out
class Conf:
    def __init__(self, path, b):
        self.b = b; c = json.load(open(path))
        self.pours, self.contacts, self.clear = c.get('pours', {}), c.get('contacts', {}), c.get('clear', {})
        self.flows, self.zone, self.rules = c.get('flows', []), c.get('zone', {}), c.get('rules', {}); self.style = c.get('style', {})
    def pad(self, name):
        ref, num = name.split('.')
        return max((p for p in self.b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num), key=area)
    def place(self, name):
        """A pad ("J1.2") or a contact ("GND tab"): its net and its middle."""
        if name in self.contacts: c = self.contacts[name]; x0, y0, x1, y1 = c['rect']; return c['net'], ((x0 + x1) / 2, (y0 + y1) / 2)
        p = self.pad(name); return p.GetNetname(), xy(p.GetPosition())
