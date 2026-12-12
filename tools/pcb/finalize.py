"""Insert the JLC 4-layer stackup (from tamanu-iti-hat, in stackup.txt) and copy board + project into the repo."""
import os, re
here = os.path.dirname(os.path.abspath(__file__))
stackup = open(os.path.join(here, 'stackup.txt')).read()
s = open('routed.kicad_pcb').read()
if '(stackup' not in s: s = s.replace('\t(setup\n', '\t(setup\n' + stackup, 1)
s = re.sub(r'\(general\n\t\t\(thickness [0-9.]+\)', '(general\n\t\t(thickness 1.6062)', s, count=1)
open(os.path.join(here, '../../crustose.kicad_pcb'), 'w').write(s)
import json
d = json.load(open(os.path.join(here, 'routing.kicad_pro')))
for c in d['net_settings']['classes']: c['clearance'] = 0.1   # project rule (as tamanu-iti-hat); routing used 0.15
json.dump(d, open(os.path.join(here, '../../crustose.kicad_pro'), 'w'), indent=2)
print('finalized')
