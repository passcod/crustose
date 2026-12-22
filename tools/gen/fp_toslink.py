"""Footprint for Multicomp Pro MP-FCR6842031T, from its datasheet (21/04/22 V1.0, page 1)."""
import sys, uuid
NS = uuid.UUID('6c0d1f3e-2b7a-4d43-9a0e-3c9f1b0a7c11')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'Toslink_TX_Multicomp_MP-FCR6842031T'
L = []
def line(x1, y1, x2, y2, layer, w):
    L.append(f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("l", len(L))}")\n\t)')
def rect(x1, y1, x2, y2, layer, w):
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w); line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)
def text(t, x, y, layer, size=1):
    L.append(f'\t(fp_text user "{t}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("t", t)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)')
# Main body 11.50 wide; its front face, meant to sit flush with the board edge, is 3.75 + 4.70 = 8.45 ahead of
# the pin row. The 9.50 wide port collar goes 2.30 further. 13.50 deep overall.
X = 5.75; YF = -8.45; YP = YF - 2.3; YB = 13.5 + YP
rect(-X, YF, X, YB, 'F.Fab', 0.1)
rect(-4.75, YP, 4.75, YF, 'F.Fab', 0.1)  # port collar
line(-X, YF + 1, -X + 1, YF, 'F.Fab', 0.1)  # chamfer marks the front
s = 0.12; o = 0.11
# silk: sides and back only (the front is the board edge)
for sx in (-1, 1): line(sx * (X + o), YF + 0.6, sx * (X + o), YB + o, 'F.SilkS', s)
line(-X - o, YB + o, X + o, YB + o, 'F.SilkS', s)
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
descr = ('Multicomp Pro MP-FCR6842031T TOSLINK transmitter jack, through-hole, right angle (element14 3712055). '
         'From the Multicomp Pro datasheet dated 21/04/22 V1.0, page 1: three 0.80 mm holes at 2.54 mm pitch; '
         'two 2.60 (+0.10/-0) mm locating holes 7.62 mm apart, centred on pin 2 and 3.75 mm from the pin row towards the opening; '
         'main body 11.50 mm wide, its front face 4.70 mm beyond the locating holes (flush with the board edge), port collar 9.50 mm wide and a further 2.30 mm, 13.50 mm deep overall; '
         '11.50 mm tall, 19.50 mm with the screw ear. Pins read 3-2-1 left to right looking into the jack, '
         'so with the opening towards -Y (up), pin 1 is at -X. The removable dust cap protrudes beyond the front face and is not drawn. '
         'Locating holes drilled at 2.65 mm, inside the stated tolerance. Also fits MP-FCR6842032T (same drawing).')
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       f'\t(descr "{descr}")\n\t(tags "toslink optical spdif transmitter MP-FCR6842031T")',
       prop('Reference', 'U**', 0, YB + 1.5, 'F.SilkS'),
       prop('Value', name, 0, YB + 3, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True, 1.27),
       prop('Description', 'TOSLINK optical transmitter, 3 V to 5 V, 16 Mb/s', 0, 0, 'F.Fab', True, 1.27),
       '\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers no)'] + L + pads + ['\t(embedded_fonts no)', f'\t(model "${{KIPRJMOD}}/3d/{name}.wrl"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
