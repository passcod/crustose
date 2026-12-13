import pcbnew, csv, sys, collections, math
# footprint -> (x, y) in mm, footprint-local (KiCad axes, unrotated): where JLC's part origin sits
CPL_OFFSET = {
    # HRO TYPE-C-31-M-17 (C283540): JLC's model sat about 1.2 mm towards the board edge in its placement preview
    # (2026-12-12), i.e. JLC's origin is the pad/hole centre, 1.165 mm behind KiCad's body-centre origin
    'USB_C_Receptacle_HRO_TYPE-C-31-M-17': (0, -1.165),
    # HRO TYPE-C-31-M-12 (C165948, J1): same in JLC's preview (2026-12-13), its pins about 1.13 mm short of the pads
    'USB_C_Receptacle_HRO_TYPE-C-31-M-12': (0, -1.13),
}
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
groups = collections.OrderedDict(); pos = []
skip = []
for f in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
    ref = f.GetReference()
    if f.IsDNP() or f.IsExcludedFromBOM() or f.IsExcludedFromPosFiles() or ref.startswith('TP') or ref in ('U5', 'BT1', 'L1'):   # hand-soldered: optical TX, the holder (JLC can't assemble it), L1 (JLC out of stock)
        skip.append(ref); continue
    fl = f.GetField('LCSC'); lcsc = fl.GetText() if fl else ''
    fp = f.GetFPID().GetLibItemName().wx_str()
    key = (fp, lcsc) if lcsc else (f.GetValue(), fp)   # one BOM line per LCSC part, whatever the values say (SW1 BOOTSEL / SW2 USER)
    g = groups.setdefault(key, [[], fp, lcsc, []]); g[3].append(ref)
    if f.GetValue() not in g[0]: g[0].append(f.GetValue())
    p = f.GetPosition()
    if fp in CPL_OFFSET:   # JLC's library part has its origin elsewhere than KiCad's: move the CPL point onto JLC's origin
        ox, oy = CPL_OFFSET[fp]; a_ = math.radians(f.GetOrientationDegrees())
        p = pcbnew.VECTOR2I(p.x + pcbnew.FromMM(ox * math.cos(a_) + oy * math.sin(a_)), p.y + pcbnew.FromMM(-ox * math.sin(a_) + oy * math.cos(a_)))
    pos.append([ref, f.GetValue(), fp, f'{pcbnew.ToMM(p.x):.4f}mm', f'{-pcbnew.ToMM(p.y):.4f}mm',
                'Top' if f.GetLayer()==pcbnew.F_Cu else 'Bottom', f'{f.GetOrientationDegrees():.1f}'])
with open(out+'/crustose-bom.csv','w',newline='') as fh:
    w = csv.writer(fh); w.writerow(['Comment','Designator','Footprint','LCSC'])
    for v,fp,l,refs in groups.values(): w.writerow(['/'.join(v), ','.join(refs), fp, l])
with open(out+'/crustose-cpl.csv','w',newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator','Val','Package','Mid X','Mid Y','Layer','Rotation'])
    w.writerows(pos)
print('skipped', skip)
print('no LCSC:', [r for v,fp,l,r in groups.values() if not l])
