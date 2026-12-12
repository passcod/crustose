"""Post-process the Specctra DSN: edge keepouts (1.5 mm, notched at edge parts) and VREG_LX on F.Cu only."""
import re, sys
p = sys.argv[1]; s = open(p).read()
x0, y0, x1, y1, w = 100000, -150000, 196000, -100000, 1500
# top-edge notches (x ranges, um) so LED1 and SW2 pads can be reached from inside
NOTCH = [(161400, 164600), (167700, 169300), (173700, 175300)]
# left-edge notch (board y range, um) for the side-view LED2 beside the holder's + end
LNOTCH = (132000, 135400)
ko = ''
for lay in ('F.Cu', 'B.Cu'):
    xs = [x0] + [v for n in NOTCH for v in n] + [x1]
    top = [(xs[i], y1 - w, xs[i + 1], y1) for i in range(0, len(xs), 2)]
    left = [(x0, y0, x0 + w, -LNOTCH[1]), (x0, -LNOTCH[0], x0 + w, y1)]
    for r in [(x0, y0, x1, y0 + w), (x1 - w, y0, x1, y1)] + left + top:
        ko += f'    (keepout "" (rect {lay} {r[0]} {r[1]} {r[2]} {r[3]}))\n'
# keep routing 1 mm clear of plain (NPTH) holes: locating pegs and holder hole
import json
for hx, hy, hd in json.load(open('npth.json')):
    for lay in ('F.Cu', 'B.Cu'):
        ko += f'    (keepout "" (circle {lay} {round((hd + 2.0) * 1000)} {round(hx * 1000)} {round(-hy * 1000)}))\n'
# RP2350 regulator copper (F.Cu zones from build.py): Freerouting does not keep other nets out of a plane,
# and drops any keepout that holds a pad centre. So keep routing out of the VREG_LX copper between the chip's
# pin tips and L1 (clipped above L1's pad) and out of the gap between L1's pads; the other zones hold pads.
def clip(pts, lo, hi):
    for yc, keep in ((lo, lambda y: y >= lo), (hi, lambda y: y <= hi)):
        out = []
        for i, (xa, ya) in enumerate(pts):
            xb, yb = pts[(i + 1) % len(pts)]
            if keep(ya): out.append((xa, ya))
            if keep(ya) != keep(yb): out.append((xa + (xb - xa) * (yc - ya) / (yb - ya), yc))
        pts = out
    return pts
lx = json.load(open('regzones.json'))[0]
for c in (clip(lx, 114.45, 117.0), [(124.7, 116.9), (125.3, 116.9), (125.3, 118.6), (124.7, 118.6)]):
    ko += '    (keepout "" (polygon F.Cu 0 ' + ' '.join(f'{round(x * 1000)} {round(-y * 1000)}' for x, y in c) + '))\n'
s = s.replace('    (boundary', ko + '    (boundary', 1)
m = re.search(r'\(class LX[^\n]*\n(.*?)\(circuit\n', s, re.S)
assert m, 'no LX class'
s = s[:m.end()] + '        (use_layer F.Cu)\n' + s[m.end():]
# pre-routed copper (GND vias under the chips, the RP2350 regulator) stays as laid
w = s.index('  (wiring'); s = s[:w] + s[w:].replace('(type route)', '(type protect)')
open(p, 'w').write(s)
print('dsn fixed')
