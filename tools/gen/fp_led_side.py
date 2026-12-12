"""Footprint for the Lite-On LTST-S270KRKT side-view (right-angle) LED, from its datasheet (spec DS22-2000-210, rev G):
package page 1, suggested soldering pads page 7."""
import sys, uuid
NS = uuid.UUID('4c1f8a2e-6b3d-4e7a-9f20-1d2c3b4a5e6f')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'LED_LiteOn_LTST-S270KRKT_SideView'
L = []
def line(x1, y1, x2, y2, layer, w):
    L.append(f'\t(fp_line\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("l", len(L))}")\n\t)')
def rect(x1, y1, x2, y2, layer, w):
    line(x1, y1, x2, y1, layer, w); line(x2, y1, x2, y2, layer, w); line(x2, y2, x1, y2, layer, w); line(x1, y2, x1, y1, layer, w)
def text(t, x, y, layer, size=1):
    L.append(f'\t(fp_text user "{t}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("t", t)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)')
# Body 1.65 long (along the pads) x 0.68 deep x 0.6 tall; the lens adds 0.47 in front (towards -Y): 1.15 deep overall.
# Pads 1.1 x 1.1, 0.9 apart (centres 2.0 apart), centred on the body.
BX = 0.825; BY = 0.34; LY = BY + 0.47
rect(-BX, -BY, BX, BY, 'F.Fab', 0.1)
rect(-0.35, -LY, 0.35, -BY, 'F.Fab', 0.1)   # lens
line(-BX + 0.3, -BY, -BX + 0.3, BY, 'F.Fab', 0.1)   # cathode end
line(-1.55, 0.85, -0.45, 0.85, 'F.SilkS', 0.12)   # cathode mark, beside pad 1
rect(-1.85, -LY - 0.25, 1.85, 0.8, 'F.CrtYd', 0.05)
text('${REFERENCE}', 0, 1.6, 'F.Fab', 0.5)
pads = []
for n, x in (('1', -1.0), ('2', 1.0)):
    pads.append(f'\t(pad "{n}" smd roundrect\n\t\t(at {x:g} 0)\n\t\t(size 1.1 1.1)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t(roundrect_rratio 0.15)\n\t\t(uuid "{u("p", n)}")\n\t)')
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("prop", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
descr = ('Lite-On LTST-S270KRKT side-view red LED (LCSC C125114). From its datasheet, spec DS22-2000-210 rev G: body 1.65 x 0.68 x 0.6 mm, '
         'lens 0.47 mm proud of the front face (1.15 mm overall depth); suggested pads 1.1 x 1.1 mm, 0.9 mm apart. Light comes out '
         'towards -Y, parallel to the board: put that side on the board edge. Pad 1 is the cathode (the datasheet cathode-mark end).')
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       f'\t(descr "{descr}")\n\t(tags "LED side view right angle LTST-S270")',
       prop('Reference', 'LED**', 0, 1.6, 'F.SilkS'),
       prop('Value', name, 0, 2.6, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True, 1.27),
       prop('Description', 'Side-view LED', 0, 0, 'F.Fab', True, 1.27),
       '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)'] + L + pads + [
       f'\t(model "${{KIPRJMOD}}/3d/{name}.wrl"\n\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)',
       '\t(embedded_fonts no)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
