"""Give board footprints the 3D model their library footprint has (custom parts)."""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for f in b.GetFootprints():
    lib = f.GetFPID().GetLibNickname().wx_str()
    if lib != 'customs': continue
    m = pcbnew.FootprintLoad(sys.argv[2], f.GetFPID().GetLibItemName().wx_str())
    if not len(m.Models()): continue
    f.Models().clear()
    for mm in m.Models(): f.Models().push_back(mm); n += 1
pcbnew.SaveBoard(sys.argv[3] if len(sys.argv) > 3 else sys.argv[1], b); print('models set', n)
# stock footprints with no stock model: point them at the project's own model in 3d/
import os, re
board = sys.argv[3] if len(sys.argv) > 3 else sys.argv[1]
d = os.path.join(os.path.dirname(os.path.abspath(board)), '3d')
own = {n[:-4] for n in os.listdir(d) if n.endswith('.wrl')}
txt = open(board).read()
txt, k = re.subn(r'\(model "\$\{KICAD10_3DMODEL_DIR\}/[^"/]+\.3dshapes/([^"/]+)\.step"',
                 lambda m: f'(model "${{KIPRJMOD}}/3d/{m.group(1)}.wrl"' if m.group(1) in own else m.group(0), txt)
open(board, 'w').write(txt); print('project models', sum(1 for n in own if f'3d/{n}.wrl' in txt))
