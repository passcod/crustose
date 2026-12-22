"""Router output (net numbers) -> tools/pcb/routes.txt (net names, tab separated), which the repo keeps.
names.py problem.txt routed.txt routes.txt"""
import sys
name = {}
for l in open(sys.argv[1]):
    if l.startswith('# '): _, n, s = l.rstrip('\n').split(' ', 2); name[n] = s
out = []
for l in open(sys.argv[2]):
    w = l.split()
    out.append('\t'.join(['VIA', name[w[1]], ' '.join(w[2:])] if w[0] == 'VIA' else ['SEG', name[w[1]], w[2], ' '.join(w[3:])]))
open(sys.argv[3], 'w').write('\n'.join(out) + '\n')
