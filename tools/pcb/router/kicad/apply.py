"""Put the router's tracks, vias and pours on the placed board, and fill them.
apply.py placed.kicad_pcb board.json problem.txt routed.txt out.kicad_pcb"""
import sys, pcbnew
from common import *
b = pcbnew.LoadBoard(sys.argv[1]); c = Conf(sys.argv[2], b)
name = {}
for l in open(sys.argv[3]):
    if l.startswith('# '): _, n, s = l.rstrip('\n').split(' ', 2); name[n] = s
net = lambda n: b.FindNet(name[n])
def pts(w): f = [float(x) for x in w]; return list(zip(f[::2], f[1::2]))
Z = {'clearance': 0.4, 'min_width': 0.25, 'gap': 0.5, 'spoke': 0.5, 'radius': 1.0} | c.zone
zones = []; tally = {}
for l in open(sys.argv[4]):
    w = l.split(); tally[w[0]] = tally.get(w[0], 0) + 1
    if w[0] == 'SEG':
        t = pcbnew.PCB_TRACK(b); p, q = pts(w[4:]); t.SetStart(V(*p)); t.SetEnd(V(*q)); t.SetWidth(MM(float(w[3]))); t.SetLayer(CU[w[2]]); t.SetNet(net(w[1])); b.Add(t)
    elif w[0] == 'VIA':
        k = net(w[1]).GetNetClassSlow(); v = pcbnew.PCB_VIA(b); v.SetPosition(V(*pts(w[2:])[0])); v.SetWidth(k.GetViaDiameter()); v.SetDrill(k.GetViaDrill()); v.SetNet(net(w[1])); b.Add(v)
    elif w[0] == 'AREA':
        z = pcbnew.ZONE(b); z.SetLayer(CU[w[2]]); z.SetNet(net(w[1])); z.SetAssignedPriority(int(w[3])); o = z.Outline(); o.NewOutline()
        for x, y in pts(w[4:]): o.Append(MM(x), MM(y))
        z.SetLocalClearance(MM(Z['clearance'])); z.SetMinThickness(MM(Z['min_width'])); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        z.SetThermalReliefGap(MM(Z['gap'])); z.SetThermalReliefSpokeWidth(MM(Z['spoke'])); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        if name[w[1]] in c.pours: z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(MM(Z['radius']))
        b.Add(z); zones.append(z)
    elif w[0] == 'VOID':
        o = zones[-1].Outline(); o.NewHole()
        for x, y in pts(w[1:]): o.Append(MM(x), MM(y), -1, o.HoleCount(0) - 1)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[5], b); print(tally)
