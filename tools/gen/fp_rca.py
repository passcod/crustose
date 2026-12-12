"""Footprint for Same Sky (CUI) RCJ-01x right-angle RCA jack, from the RCJ-01 datasheet dated 11/21/2022, page 2."""
import sys, uuid
NS = uuid.UUID('9a4e2f10-7c3b-4b8e-a1d2-5e6f7a8b9c0d')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'RCA_SameSky_RCJ-01x_Horizontal'
L = []
def line(x1, y1, x2, y2, layer, w):
    L.append(f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("l", len(L))}")\n\t)')
def rect(x1, y1, x2, y2, layer, w):
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w); line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)
def text(t, x, y, layer, size=1):
    L.append(f'\t(fp_text user "{t}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("t", t)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)')
# Origin: the front shield hole. Body face 0.7 mm in front of it (towards -Y); body 10.6 wide, ~6.5 deep;
# barrel dia 8.3, ~8 mm beyond the face (14.5 overall depth).
X = 5.3; YF = -0.7; YB = YF + 6.5; YP = YB - 14.5; R = 4.15
rect(-X, YF, X, YB, 'F.Fab', 0.1)
rect(-R, YP, R, YF, 'F.Fab', 0.1)
s = 0.12; o = 0.11
# silk: sides and back of the body, clear of the pads
for sx in (-1, 1):
    line(sx * (X + o), YF - o, sx * (X + o), 2.4, 'F.SilkS', s)
line(-X - o, YF - o, -2.2, YF - o, 'F.SilkS', s); line(2.2, YF - o, X + o, YF - o, 'F.SilkS', s)
c = 0.25
rect(-6.8 - c, YP - c, 6.8 + c, 6.3 + c, 'F.CrtYd', 0.05)  # pads stick out past the body
text('${REFERENCE}', 0, 2.25, 'F.Fab', 0.8)
text('opening', 0, YP + 1.2, 'F.Fab', 0.8)
pads = []
def th(n, x, y, size, drill, shape='circle', k=0):
    pads.append(f'\t(pad "{n}" thru_hole {shape}\n\t\t(at {x:g} {y:g})\n\t\t(size {size:g} {size:g})\n\t\t(drill {drill:g})\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(uuid "{u("p", n, k)}")\n\t)')
# Pad numbers follow KiCad's Connector:Conn_Coaxial symbol (1 = centre, 2 = shield);
# the datasheet numbers them the other way round.
th('1', 0, 4.5, 2.6, 1.7, 'rect')
for k, (x, y) in enumerate(((0, 0), (-5, 4.5), (5, 4.5))):
    th('2', x, y, 3.6, 2.6, k=k)
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("prop", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
descr = ('Same Sky (formerly CUI Devices) RCJ-01x RCA jack, through-hole, right angle (RCJ-017 = orange, LCSC C22359757). '
         'From the RCJ-01 datasheet dated 11/21/2022, page 2, recommended PCB layout: three 2.6 mm shield holes, one at the front '
         'and two 10.0 mm apart in a row 4.5 mm behind it, with a 1.7 mm centre-contact hole between them; body face 0.7 mm in front '
         'of the front hole; body 10.6 mm wide, 14.5 mm deep including the 8.3 mm barrel. Pad 1 is the centre contact and pad 2 the '
         'shield, to match the Conn_Coaxial symbol; the datasheet numbers them the other way round. Opening towards -Y.')
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       f'\t(descr "{descr}")\n\t(tags "rca phono jack coax spdif RCJ-017")',
       prop('Reference', 'J**', 0, 7.8, 'F.SilkS'),
       prop('Value', name, 0, 9.3, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True, 1.27),
       prop('Description', 'RCA jack, right angle', 0, 0, 'F.Fab', True, 1.27),
       '\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers no)'] + L + pads + ['\t(embedded_fonts no)', f'\t(model "${{KIPRJMOD}}/3d/{name}.wrl"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
