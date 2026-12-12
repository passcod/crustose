import pcbnew, sys
mm = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
print(pcbnew.ImportSpecctraSES(b, sys.argv[2]))
# widen router neck-downs to the 0.16 mm minimum
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA' and t.GetWidth() < mm(0.16): t.SetWidth(mm(0.16))
# GND pours on the outer layers
gnd = b.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(gnd)
    o = z.Outline(); o.NewOutline()
    for x, y in ((100.5, 100.5), (195.5, 100.5), (195.5, 149.5), (100.5, 149.5)): o.Append(mm(x), mm(y))
    z.SetLocalClearance(mm(0.25)); z.SetMinThickness(mm(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
# silkscreen references: try spots around each part, hide if none is clear
import silk; silk.labels(b); silk.fix(b); silk.fab(b)   # port labels first, then references around them
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[3], b)
