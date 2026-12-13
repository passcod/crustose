"""Footprint for the Abracon AOTA-B201610S3R3-101-T as in the Raspberry Pi RP2350A minimal design (R4):
pads 0.7 x 1.7 mm at +-0.7 mm, polarity dot by pad 1. Pad 1 (the dot) is +1V1, pad 2 VREG_LX."""
import sys, uuid
NS = uuid.UUID('6c1f2b8e-1a43-4c55-9d2e-5f0a7b3c9e12')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'L_Abracon_AOTA-B201610S_RPi'
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("p", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
def rect(x1, y1, x2, y2, layer, w):
    return f'\t(fp_rect\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("r", layer, x1)}")\n\t)'
def dot(x, y, r, layer):
    return f'\t(fp_circle\n\t\t(center {x:g} {y:g})\n\t\t(end {x + r:g} {y:g})\n\t\t(stroke\n\t\t\t(width 0.1)\n\t\t\t(type solid)\n\t\t)\n\t\t(fill yes)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("c", layer)}")\n\t)'
# L1 is hand-fitted (JLC has no stock): no paste opening, so JLC's stencil leaves the pads with only the HASL coat
# instead of reflowed lumps of high-temperature solder. Put "F.Paste" back if JLC assembles it again.
LAYERS = '"F.Cu" "F.Mask"'
pads = [f'\t(pad "{n}" smd roundrect\n\t\t(at {x:g} 0)\n\t\t(size 0.7 1.7)\n\t\t(layers {LAYERS})\n\t\t(roundrect_rratio 0.1)\n\t\t(uuid "{u("pad", n)}")\n\t)'
        for n, x in (('1', -0.7), ('2', 0.7))]
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       '\t(descr "Abracon AOTA-B201610S3R3-101-T, 2.0x1.6x1.0 mm, polarity-marked; land pattern and dot as in the Raspberry Pi RP2350A minimal design R4. Pad 1 = dot.")',
       '\t(tags "inductor Abracon AOTA RP2350 polarity")',
       prop('Reference', 'L**', 0, -1.6, 'F.SilkS'), prop('Value', name, 0, 1.6, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True), prop('Description', '', 0, 0, 'F.Fab', True),
       '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)',
       rect(-1.105, -0.905, 1.105, 0.905, 'F.CrtYd', 0.05), rect(-1.005, -0.805, 1.005, 0.805, 'F.Fab', 0.1),
       dot(-1.4, 0.7, 0.155, 'F.SilkS'), dot(-0.7, 0.55, 0.1, 'F.Fab')] + pads + [
       '\t(embedded_fonts no)',
       '\t(model "${KICAD10_3DMODEL_DIR}/Inductor_SMD.3dshapes/L_Abracon_AOTA-B201610S.step"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
