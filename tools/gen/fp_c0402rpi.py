"""0402 capacitor land pattern from the Raspberry Pi RP2350A minimal design (generic_capc1005x50_wide): pads 0.47 x 0.55 mm at +-0.515 mm."""
import sys, uuid
NS = uuid.UUID('9b0e7d21-3c5a-4f6e-8a1b-2d4c6e8f0a13')
def u(*a): return str(uuid.uuid5(NS, '/'.join(map(str, a))))
name = 'C_0402_1005Metric_RPi'
def prop(k, v, x, y, layer, hide=False, size=1):
    h = '\n\t\t(hide yes)' if hide else ''
    return f'\t(property "{k}" "{v}"\n\t\t(at {x:g} {y:g} 0)\n\t\t(layer "{layer}"){h}\n\t\t(uuid "{u("p", k)}")\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {size:g} {size:g})\n\t\t\t\t(thickness {size*0.15:g})\n\t\t\t)\n\t\t)\n\t)'
def rect(x1, y1, x2, y2, layer, w):
    return f'\t(fp_rect\n\t\t(start {x1:g} {y1:g})\n\t\t(end {x2:g} {y2:g})\n\t\t(stroke\n\t\t\t(width {w:g})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer "{layer}")\n\t\t(uuid "{u("r", layer)}")\n\t)'
pads = [f'\t(pad "{n}" smd roundrect\n\t\t(at {x:g} 0)\n\t\t(size 0.47 0.55)\n\t\t(layers "F.Cu" "F.Mask" "F.Paste")\n\t\t(roundrect_rratio 0.25)\n\t\t(uuid "{u("pad", n)}")\n\t)' for n, x in (('1', -0.515), ('2', 0.515))]
out = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n\t(layer "F.Cu")',
       '\t(descr "0402 capacitor, land pattern of the Raspberry Pi RP2350A minimal design R4 (generic_capc1005x50_wide)")', '\t(tags "capacitor 0402")',
       prop('Reference', 'C**', 0, -1.0, 'F.SilkS'), prop('Value', name, 0, 1.0, 'F.Fab'),
       prop('Datasheet', '', 0, 0, 'F.Fab', True), prop('Description', '', 0, 0, 'F.Fab', True),
       '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)',
       rect(-0.85, -0.375, 0.85, 0.375, 'F.CrtYd', 0.05), rect(-0.5, -0.25, 0.5, 0.25, 'F.Fab', 0.1)] + pads + [
       '\t(embedded_fonts no)',
       '\t(model "${KICAD10_3DMODEL_DIR}/Capacitor_SMD.3dshapes/C_0402_1005Metric.step"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)\n)\n']
open(sys.argv[1], 'w').write('\n'.join(out))
