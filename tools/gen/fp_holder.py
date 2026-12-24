"""Footprint for MYOUNG BH-18650-B1BA002 (LCSC C2988620), from its datasheet drawing WD-CP-0088 (2018-11-14), PCB layout diagram."""
import sys, uuid
NS = uuid.UUID('0b7e1c55-4f0a-4e65-8d9b-6a1f2c3d4e51')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'BatteryHolder_MYOUNG_BH-18650-B1BA002'
L = []
def line(x1, y1, x2, y2, layer, w):
    L.append(f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("l", len(L))}")\n\t)')
def rect(x1, y1, x2, y2, layer, w):
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w); line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)
def text(t, x, y, layer, size=1):
    L.append(f'\t(fp_text user "{t}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("t", t, x)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)')
PX = 79.26 / 2            # pad centres
PW, PH = 7.77, 7.35       # pad size
EXT = 1.3                 # pads lengthened outward past the contact ends, for hand soldering (JLC can't assemble the holder)
HX, HY, HD = 35.84, 8, 2.40  # locating hole
BX, BY = 77.05 / 2, 20.65 / 2  # housing
CX = 86.03 / 2            # contacts, overall
rect(-BX, -BY, BX, BY, 'F.Fab', 0.1)
rect(-CX, -PH / 2, -BX, PH / 2, 'F.Fab', 0.1)
rect(BX, -PH / 2, CX, PH / 2, 'F.Fab', 0.1)
# cell outline (65 x 18.5) inside the holder
rect(-32.5, -9.25, 32.5, 9.25, 'F.Fab', 0.1)
s = 0.12; o = 0.11
# silk: long sides only, clear of the pads and the holes
for sy in (-1, 1):
    line(-BX + 3, sy * (BY + o), BX - 6, sy * (BY + o), 'F.SilkS', s)
# polarity on silk, inside the body near each pad
for sx, t in ((1, '+'), (-1, '-')):
    text(t, sx * (BX - 6), -BY + 3, 'F.SilkS', 2)
# courtyard: the housing plus the contact tabs, not the empty corners beside the tabs (the RCA jack sits in one)
hx, hy, tx, ty = BX + 0.25, BY + 0.25, CX + EXT + 0.25, PH / 2 + 0.25
c = [(-hx, -hy), (hx, -hy), (hx, -ty), (tx, -ty), (tx, ty), (hx, ty), (hx, hy), (-hx, hy), (-hx, ty), (-tx, ty), (-tx, -ty), (-hx, -ty)]
for a, b in zip(c, c[1:] + c[:1]): line(*a, *b, 'F.CrtYd', 0.05)
text('${REFERENCE}', 0, 0, 'F.Fab', 2)
pads = []
for n, x in (('1', PX + EXT / 2), ('2', -PX - EXT / 2)):
    pads.append(f'\t(pad "{n}" smd rect\n\t\t(at {x:g} 0)\n\t\t(size {PW + EXT:g} {PH:g})\n\t\t(layers "F.Cu" "F.Mask")\n\t\t(uuid "{u("p", n)}")\n\t)')
for j, y in enumerate((HY,)):
    pads.append(f'\t(pad "" np_thru_hole circle\n\t\t(at {HX:g} {y:g})\n\t\t(size {HD:g} {HD:g})\n\t\t(drill {HD:g})\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(uuid "{u("h", j)}")\n\t)')
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("prop", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
descr = ('MYOUNG BH-18650-B1BA002 single 18650 holder, surface mount, LCSC C2988620. '
         'From the MYOUNG drawing WD-CP-0088 (2018-11-14), PCB layout diagram: two 7.77 x 7.35 mm pads, 79.26 mm apart centre to centre, each lengthened 1.3 mm outward for hand soldering; '
         'no paste openings, as it is soldered by hand; one 2.40 mm locating hole 35.84 mm from the centre towards the + end and 8 mm off the pad axis. '
         'The layout is captioned Bottom View, but it agrees with the holder top view on the same sheet (- left, + right, peg circle '
         'below the axis at the + end), so it is used as drawn, seen from the top: hole at (+35.84, +8), + at pad 1. Housing 77.05 x 20.65 mm, contacts 86.03 mm overall, 14.86 mm tall.')
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       f'\t(descr "{descr}")\n\t(tags "battery holder 18650 smd BH-18650-B1")',
       prop('Reference', 'BT**', 0, -BY - 1.5, 'F.SilkS'),
       prop('Value', name, 0, BY + 1.5, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True, 1.27),
       prop('Description', '18650 cell holder, SMD', 0, 0, 'F.Fab', True, 1.27),
       '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)'] + L + pads + ['\t(embedded_fonts no)', f'\t(model "${{KIPRJMOD}}/3d/{name}.wrl"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
