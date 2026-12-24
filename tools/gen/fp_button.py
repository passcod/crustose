#!/usr/bin/env python3
"""Alps SKRTLAE010 side-push button, from its datasheet's land pattern (button towards +Y). Changed from it: the pads
beside the guide-boss holes are trimmed so that JLC's 0.2 mm from copper to an unplated hole holds (the datasheet
leaves 0.1): pads 1 end 0.25 behind the holes and 0.05 further in, the tabs' pads start 0.1 further forward."""
import sys
name = 'SW_Alps_SKRTLAE010_SidePush'
out = ['(footprint "%s"' % name, '\t(version 20241229)\n\t(generator "crustose-gen")\n\t(layer "F.Cu")',
       '\t(descr "Alps SKRTLAE010 side-push tactile switch, 1.6 N, guide bosses, https://www.alps.com/prod/info/E/HTML/Tact/SurfaceMount/SKRT/SKRTLAE010.html")',
       '\t(tags "tactile switch side push right angle")', '\t(attr smd)']
def text(kind, s, y, layer):
    out.append('\t(property "%s" "%s"\n\t\t(at 0 %s 0)\n\t\t(layer "%s")\n\t\t(effects (font (size 1 1) (thickness 0.15)))\n\t)' % (kind, s, y, layer))
text('Reference', 'REF**', -2.7, 'F.SilkS'); text('Value', name, 3.1, 'F.Fab')
def line(x1, y1, x2, y2, layer, w): out.append('\t(fp_line (start %s %s) (end %s %s) (stroke (width %s) (type solid)) (layer "%s"))' % (x1, y1, x2, y2, w, layer))
def path(pts, layer, w):
    for a, b in zip(pts, pts[1:]): line(*a, *b, layer, w)
for s in (-1, 1): path([(s * 1.8, -1.5), (s * 2.4, -1.5), (s * 2.4, -0.65)], 'F.SilkS', 0.12)
path([(-2.25, -1.35), (2.25, -1.35), (2.25, 1.21), (1, 1.21), (1, 2.05), (-1, 2.05), (-1, 1.21), (-2.25, 1.21), (-2.25, -1.35)], 'F.Fab', 0.1)
line(-1, 1.21, 1, 1.21, 'F.Fab', 0.1)
path([(-2.83, -2.15), (2.83, -2.15), (2.83, 2.3), (-2.83, 2.3), (-2.83, -2.15)], 'F.CrtYd', 0.05)
def pad(n, x, y, w, h): out.append('\t(pad "%s" smd roundrect (at %s %s) (size %s %s) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.25))' % (n, x, y, w, h))
for s in (-1, 1):
    out.append('\t(pad "" np_thru_hole circle (at %s 0) (size 0.9 0.9) (drill 0.9) (layers "*.Cu" "*.Mask"))' % (s * 2.125))
    pad('1', s * 1.2, -1.075, 0.7, 1.65); pad('MP', s * 1.85, 1.1, 1.3, 0.8)
pad('2', 0, -1.075, 0.6, 1.65)
out.append('\t(model "${KIPRJMOD}/3d/%s.wrl"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n\t\t(rotate (xyz 0 0 0))\n\t)' % name)
out.append(')')
open(sys.argv[1], 'w').write('\n'.join(out) + '\n')
