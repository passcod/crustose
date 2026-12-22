"""Footprint for Multicomp Pro MP-FCR6842032R (Cliff FCR6842032R), from the Cliff datasheet v1.1 (24-05-2021), page 2."""
import sys, uuid
NS = uuid.UUID('6c0d1f3e-2b7a-4d43-9a0e-3c9f1b0a7c12')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'Toslink_RX_Multicomp_MP-FCR6842032R'
L = []
def line(x1, y1, x2, y2, layer, w):
    L.append(f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("l", len(L))}")\n\t)')
def rect(x1, y1, x2, y2, layer, w):
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w); line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)
def text(t, x, y, layer, size=1):
    L.append(f'\t(fp_text user "{t}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("t", t)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)')
# Main body 11.5 wide (as the transmitter's drawing, same moulding); body face 3.75 + 4.7 = 8.45 ahead of the pin row, port a further 2.3, depth 13.6 overall.
X = 5.75; YF = -8.45; YP = YF - 2.3; YB = 13.6 + YP
rect(-X, YF, X, YB, 'F.Fab', 0.1)
rect(-4.75, YP, 4.75, YF, 'F.Fab', 0.1)  # port collar
line(-X, YF + 1, -X + 1, YF, 'F.Fab', 0.1)  # chamfer marks the front
s = 0.12; o = 0.11
# silk: sides and back, and the step at the front
for sx in (-1, 1): line(sx * (X + o), YF - o, sx * (X + o), YB + o, 'F.SilkS', s)
line(-X - o, YB + o, X + o, YB + o, 'F.SilkS', s)
for sx in (-1, 1): line(sx * (X + o), YF - o, sx * 4.9, YF - o, 'F.SilkS', s)
# pin 1 marker on silk, outside the body next to pin 1 (west)
line(-X - 0.45, 0, -X - 0.25, 0, 'F.SilkS', s)
c = 0.25
rect(-X - c, YP - c, X + c, YB + c, 'F.CrtYd', 0.05)
text('${REFERENCE}', 0, 1.8, 'F.Fab')
text('opening', 0, YF + 1.2, 'F.Fab', 0.8)
pads = []
for i, x in ((1, -2.54), (2, 0), (3, 2.54)):
    shape = 'rect' if i == 1 else 'circle'
    pads.append(f'\t(pad "{i}" thru_hole {shape}\n\t\t(at {x:g} 0)\n\t\t(size 1.5 1.5)\n\t\t(drill 0.8)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n\t\t(uuid "{u("p", i)}")\n\t)')
for j, x in enumerate((-3.81, 3.81)):
    pads.append(f'\t(pad "" np_thru_hole circle\n\t\t(at {x:g} -3.75)\n\t\t(size 2.65 2.65)\n\t\t(drill 2.65)\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(uuid "{u("h", j)}")\n\t)')
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("prop", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
descr = ('Multicomp Pro MP-FCR6842032R TOSLINK receiver jack, through-hole, right angle (element14 3958909; Cliff FCR6842032R). '
         'From the Cliff datasheet v1.1 dated 24-05-2021, page 2: three pins at 2.54 mm pitch; two locating pegs 7.6 mm apart, '
         'centred on pin 2 and 3.75 mm from the pin row towards the opening; main body 11.5 mm wide, its face 4.7 mm beyond the pegs, '
         'port collar 9.5 mm wide and a further 2.3 mm, 13.6 mm deep overall. Same pin and peg layout as the MP-FCR6842031T transmitter '
         '(pegs 7.62 mm there), so the same holes are used: 0.8 mm pin holes, 2.65 mm peg holes. Pins read 3-2-1 left to right '
         'looking into the jack: with the opening towards -Y (up), pin 1 is at -X. Pin 1 Vout, 2 GND, 3 Vcc.')
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       f'\t(descr "{descr}")\n\t(tags "toslink optical spdif receiver MP-FCR6842032R")',
       prop('Reference', 'U**', 0, YB + 1.5, 'F.SilkS'),
       prop('Value', name, 0, YB + 3, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True, 1.27),
       prop('Description', 'TOSLINK optical receiver, 2.7 V to 5.5 V, 16 Mb/s', 0, 0, 'F.Fab', True, 1.27),
       '\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers no)'] + L + pads + ['\t(embedded_fonts no)', f'\t(model "${{KIPRJMOD}}/3d/{name}.wrl"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
