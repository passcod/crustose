import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
print('classes', [str(k) for k in b.GetDesignSettings().m_NetSettings.GetNetclasses().keys()] if hasattr(b.GetDesignSettings().m_NetSettings,'GetNetclasses') else '?')
print(pcbnew.ExportSpecctraDSN(b, sys.argv[2]))
import json
holes = []
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH and 'USB_C' not in f.GetFPID().GetLibItemName().wx_str():
            q = p.GetPosition(); holes.append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y), pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y))))
json.dump(holes, open('npth.json', 'w')); print('npth', len(holes))
