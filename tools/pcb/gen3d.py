"""Simple VRML 3D models (boxes and cylinders), in footprint coordinates (mm, KiCad y down).
KiCad reads VRML in 0.1 inch units, with model y = -footprint y and z up from the board surface."""
import math, os, sys
S = 1 / 2.54
class W:
    def __init__(self): self.shapes = []
    def _shape(self, pts, faces, col, shin=0.3):
        P = ', '.join(f'{x*S:.4f} {-y*S:.4f} {z*S:.4f}' for x, y, z in pts)
        F = ', '.join(' '.join(str(i) for i in f) + ' -1' for f in faces)
        self.shapes.append(f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {col[0]} {col[1]} {col[2]} specularColor 0.3 0.3 0.3 shininess {shin} }} }}\n'
                           f'  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {P} ] }} coordIndex [ {F} ] }} }}')
    def box(self, x0, y0, x1, y1, z0, z1, col, shin=0.3):
        p = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self._shape(p, f, col, shin)
    def cyl(self, axis, c, r, a0, a1, col, n=32, shin=0.3):
        """Cylinder along axis 'x'|'y'|'z'; c = centre in the other two axes (in x,y,z order); a0..a1 along the axis."""
        p = []
        for a in (a0, a1):
            for k in range(n):
                t = 2 * math.pi * k / n; u, v = c[0] + r * math.cos(t), c[1] + r * math.sin(t)
                p.append({'x': (a, u, v), 'y': (u, a, v), 'z': (u, v, a)}[axis])
        f = [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)]   # outward normals
        f += [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        self._shape(p, f, col, shin)
    def save(self, path):
        open(path, 'w').write('#VRML V2.0 utf8\n# crustose simplified model (render and case planning only)\n' + '\n'.join(self.shapes) + '\n')
BLACK, DARK, METAL, GOLD = (0.08, 0.08, 0.08), (0.18, 0.18, 0.2), (0.75, 0.75, 0.78), (0.85, 0.7, 0.3)
BLUE, ORANGE, RED, WHITE = (0.15, 0.35, 0.75), (0.95, 0.5, 0.1), (0.7, 0.1, 0.1), (0.9, 0.9, 0.88)

def holder(path):
    w = W(); hx, hy, H = 38.53, 10.33, 14.86
    w.box(-hx, -hy, hx, hy, 0, 1.5, BLACK)                         # base
    for s in (-1, 1):
        w.box(-hx, s * hy - (1.0 if s > 0 else 0), hx, s * hy + (1.0 if s < 0 else 0), 0, 8.0, BLACK)  # side rails
        x0, x1 = (hx - 3.0, hx) if s > 0 else (-hx, -hx + 3.0)
        w.box(x0, -hy, x1, hy, 0, H, BLACK)                        # end walls
        w.box(s * 38.5 if s < 0 else 38.5, -3.68, s * 43.0, 3.68, 0, 0.3, METAL)   # solder tabs
        w.box(s * 35.0, -3.0, s * 35.5, 3.0, 1.5, 13.0, METAL)     # contact springs
    cz = 1.5 + 9.15                                                # cell, + end at +x (pad 1)
    w.cyl('x', (0, cz), 9.15, -32.4, 31.4, BLUE, 48)
    w.cyl('x', (0, cz), 9.15, 31.4, 32.4, METAL, 48)
    w.cyl('x', (0, cz), 3.5, 32.4, 33.2, METAL, 24)
    w.cyl('x', (0, cz), 9.16, -32.6, -32.4, METAL, 48)
    w.save(path)
def toslink(path, rx):
    """11.5 wide and tall, 9.5 collar 2.3 proud, screw ear to 19.5; both jacks share the moulding."""
    w = W(); rear = 2.85 if rx else 2.75; fy = -10.75
    w.box(-5.75, -8.45, 5.75, rear, 0, 11.5, BLACK)
    w.box(-4.75, fy, 4.75, -8.45, 1.9, 10.1, BLACK)                 # port collar
    w.box(-2.6, fy - 0.05, 2.6, fy, 3.4, 8.6, DARK)                 # square port opening
    w.cyl('y', (0, 6.0), 1.0, fy - 0.08, fy - 0.05, RED if not rx else DARK, 16)
    w.box(-2.6, -7.4, 2.6, -1.2, 11.5, 16.0, BLACK)                 # ear and its screw hole
    w.cyl('y', (0, 16.0), 3.5, -8.4, -0.3, BLACK, 32)
    w.cyl('y', (0, 16.0), 1.2, -8.45, -8.4, DARK, 16)
    w.save(path)
def rca(path):
    w = W(); az = 6.5
    w.box(-5.3, -0.7, 5.3, 5.8, 0, 12.5, BLACK)
    w.cyl('y', (0, az), 4.1, -8.7, -0.7, METAL, 40, 0.6)
    w.cyl('y', (0, az), 3.2, -8.75, -0.7, ORANGE, 32)
    w.cyl('y', (0, az), 1.0, -8.8, -0.7, DARK, 16)
    w.save(path)
def usbc(path, hy, mouth):
    w = W()
    w.box(-4.47, -hy, 4.47, hy, 0, 3.26, METAL, 0.6)
    w.box(-3.6, mouth - 0.05 if mouth > 0 else mouth, 3.6, mouth if mouth > 0 else mouth + 0.05, 0.6, 2.66, DARK)
    w.save(path)
def button_side(path):
    """Alps SKRTLAE010: 4.5 x 2.56 x 3.3 body, 2 mm button 0.84 proud at 1.7 up, two guide bosses."""
    w = W()
    w.box(-2.1, -1.35, 2.1, 1.0, 0.05, 3.2, BLACK)
    w.box(-2.25, 1.0, 2.25, 1.21, 0, 3.3, METAL, 0.6)
    for s in (-1, 1):
        w.box(s * 2.1, -0.35, s * 2.25, 1.0, 0.7, 3.2, METAL, 0.6); w.box(s * 2.1, -0.35, s * 2.25, 0.35, -0.45, 0.7, METAL, 0.6)
    for x, h in ((-1.225, 0.325), (0, 0.25), (1.225, 0.325)): w.box(x - h, -1.5, x + h, -1.35, 0, 0.3, METAL, 0.6)
    w.cyl('y', (0, 1.7), 1.0, 1.21, 2.05, BLACK, 32)
    w.save(path)
def led_side(path):
    """LTST-S270KRKT: 1.65 x 0.68 x 0.6 body, clear lens 0.47 proud towards -Y, tin end caps."""
    w = W()
    w.box(-0.6, -0.34, 0.6, 0.34, 0, 0.6, WHITE)
    for sx in (-1, 1): w.box(sx * 0.6, -0.34, sx * 0.825, 0.34, 0, 0.6, METAL, 0.6)
    w.box(-0.35, -0.81, 0.35, -0.34, 0.08, 0.52, RED, 0.8)
    w.save(path)
def jack(path):
    """PJ-31060 (HOOYA drawing A2): 6.2 x 12 body 4.0 tall, round collar 2 mm proud of it and 0.6 below the board
    surface, front tongue 3.0 x 0.95 in the board notch."""
    w = W(); ax = 1.9
    w.box(-3.1, -7.15, 3.1, 4.85, 0.02, 4.0, BLACK)
    w.box(-1.5, -7.15, 1.5, -6.2, -0.4, 0.02, BLACK)
    w.cyl('y', (0, ax), 2.5, -9.15, -7.15, BLACK, 48)
    w.cyl('y', (0, ax), 1.8, -9.18, -9.15, DARK, 32)
    w.cyl('z', (0, 3.4), 0.55, -0.6, 0.02, BLACK, 20)
    for x, y in ((-3.65, -4.35), (-3.65, -1.65), (-3.65, 3.45), (3.65, -4.35), (3.65, 2.15), (3.65, 4.35)):
        w.box(x - 0.55, y - 0.5, x + 0.55, y + 0.5, 0, 0.2, GOLD)
    w.save(path)
if __name__ == '__main__':
    repo = sys.argv[1]
    holder(os.path.join(repo, 'BatteryHolder_MYOUNG_BH-18650-B1BA002.wrl'))
    toslink(os.path.join(repo, 'Toslink_TX_Multicomp_MP-FCR6842031T.wrl'), False)
    toslink(os.path.join(repo, 'Toslink_RX_Multicomp_MP-FCR6842032R.wrl'), True)
    rca(os.path.join(repo, 'RCA_SameSky_RCJ-01x_Horizontal.wrl'))
    import pcbnew
    for n, hy in (('USB_C_Receptacle_HRO_TYPE-C-31-M-12', 3.65), ('USB_C_Receptacle_HRO_TYPE-C-31-M-17', 3.4)):
        m = pcbnew.FootprintLoad('/usr/share/kicad/footprints/Connector_USB.pretty', n)
        py = sum(pcbnew.ToMM(p.GetPosition().y) for p in m.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD) / max(1, sum(1 for p in m.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD))
        usbc(os.path.join(repo, n + '.wrl'), hy, hy if py < 0 else -hy)   # mouth opposite the SMD pad row
        print(n, 'smd pad row y', round(py, 2))
    jack(os.path.join(repo, 'Jack_3.5mm_PJ31060-I_Horizontal.wrl'))
    button_side(os.path.join(repo, 'SW_Alps_SKRTLAE010_SidePush.wrl'))
    led_side(os.path.join(repo, 'LED_LiteOn_LTST-S270KRKT_SideView.wrl'))
    print('models written')
