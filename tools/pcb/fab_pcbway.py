"""Full-assembly BOM and CPL for a PCBWay (or any non-JLC) quote: every part fitted, including the ones the JLC
build leaves off (BT1, U5, U7, J3, J4). Manufacturer part numbers come from mpn.json (taken from JLC's part
pages for the LCSC codes, plus the parts JLC doesn't stock). Positions are KiCad's own footprint origins and
rotations (no JLC corrections). Test points (bare pads), mounting and tooling holes are not parts."""
import pcbnew, csv, sys, os, json, collections
here = os.path.dirname(os.path.abspath(__file__))
MPN = json.load(open(os.path.join(here, 'mpn.json')))
NOTE = {
    'BT1': 'Battery holder, SMD; no cell supplied',
    'U5': 'Through-hole; optical output port, opening at the board edge',
    'U7': 'Through-hole; optical input port. Optional in the design, fitted for this quote',
    'J3': 'Debug header. Optional in the design, fitted for this quote',
    'J4': 'RCA coax output. Optional in the design, fitted for this quote',
    'J5': 'SMD; mouth at the board edge, front collar overhangs the edge by 2 mm',
    'SW1': 'Side push: button faces out over the board edge', 'SW2': 'Side push: button faces out over the board edge', 'SW3': 'Side push: button faces out over the board edge',
    'C37': 'Polarised: + on pad 1', 'C38': 'Polarised: + on pad 1',
    'L1': 'Polarity-marked: dot on pad 1',
}
# Package names as the part's datasheet gives them: some KiCad footprints are named for a similar part or carry
# our own suffixes, which assemblers can read as a mismatch.
PKG = {
    'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm': 'ESOP-8 (SOIC-8, exposed pad)',
    'C_0402_1005Metric_RPi': '0402 (1005 metric)', 'C_0402_1005Metric': '0402 (1005 metric)',
    'R_0402_1005Metric': '0402 (1005 metric)', 'C_0603_1608Metric': '0603 (1608 metric)',
    'R_0603_1608Metric': '0603 (1608 metric)', 'C_0805_2012Metric': '0805 (2012 metric)',
    'L_Abracon_AOTA-B201610S_RPi': '0806 (2016 metric), AOTA-B201610S',
    'RCA_SameSky_RCJ-01x_Horizontal': 'RCJ-017, right angle, through-hole',
    'D_SOD-123': 'SOD-123', 'SOT-23': 'SOT-23', 'SOT-23-3': 'SOT-23', 'SOT-23-6': 'SOT-23-6',
    'SOT-363_SC-70-6': 'SOT-363 (SC-88, 6-pin)',
    'QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm': 'QFN-60 7x7 mm, 0.4 mm pitch, exposed pad',
    'Crystal_SMD_3225-4Pin_3.2x2.5mm': 'SMD 3225, 4-pin (3.2x2.5 mm)',
    'USB_C_Receptacle_HRO_TYPE-C-31-M-12': 'TYPE-C-31-M-12, SMD', 'USB_C_Receptacle_HRO_TYPE-C-31-M-17': 'TYPE-C-31-M-17, SMD',
    'LED_LiteOn_LTST-S270KRKT_SideView': 'LTST-S270KRKT, side view', 'SW_Alps_SKRTLAE010_SidePush': 'SKRTLAE010, SMD, side push',
    'BatteryHolder_MYOUNG_BH-18650-B1BA002': 'BH-18650-B1BA002, SMD',
    'Toslink_TX_Multicomp_MP-FCR6842031T': 'MP-FCR6842031T, through-hole', 'Toslink_RX_Multicomp_MP-FCR6842032R': 'MP-FCR6842032R, through-hole',
    'Texas_RHB0032E_VQFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm': 'VQFN-32 5x5 mm, 0.5 mm pitch, exposed pad (RHB)',
    'CP_EIA-3528-21_Kemet-B': 'Tantalum case B, 3528-21', 'Jack_3.5mm_PJ31060-I_Horizontal': 'PJ-31060, SMD',
    'PinHeader_1x06_P2.54mm_Vertical': '1x6 pin header, 2.54 mm, vertical',
}
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
groups = collections.OrderedDict(); pos = []; missing = []
for f in sorted(b.GetFootprints(), key=lambda f: (f.GetReference().rstrip('0123456789'), int(f.GetReference()[len(f.GetReference().rstrip('0123456789')):] or 0))):
    ref = f.GetReference()
    if ref.startswith(('TP', 'H', 'TH')): continue
    fl = f.GetField('LCSC'); lcsc = fl.GetText() if fl else ''
    m = MPN.get(lcsc) or MPN.get('_' + ref)
    if not m: missing.append(ref); continue
    fp = f.GetFPID().GetLibItemName().wx_str()
    tht = bool(f.GetAttributes() & pcbnew.FP_THROUGH_HOLE)
    key = (m['mpn'], PKG[fp])
    g = groups.setdefault(key, dict(refs=[], vals=[], m=m, fp=fp, lcsc=lcsc, tht=tht))
    g['refs'].append(ref)
    if f.GetValue() not in g['vals']: g['vals'].append(f.GetValue())
    p = f.GetPosition()
    pos.append([ref, f'{pcbnew.ToMM(p.x):.4f}', f'{-pcbnew.ToMM(p.y):.4f}', 'Top' if f.GetLayer() == pcbnew.F_Cu else 'Bottom',
                f'{f.GetOrientationDegrees() % 360:.1f}'])
with open(os.path.join(out, 'crustose-bom-pcbway.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['Item #', 'Designator', 'Qty', 'Manufacturer', 'Mfg Part #', 'Description / Value', 'Package/Footprint', 'Type', 'LCSC # (reference)', 'Notes'])
    for i, g in enumerate(groups.values(), 1):
        notes = '; '.join(dict.fromkeys(NOTE[r] for r in g['refs'] if r in NOTE))
        w.writerow([i, ','.join(g['refs']), len(g['refs']), g['m']['mfr'], g['m']['mpn'], '/'.join(g['vals']) + ' - ' + g['m']['desc'].replace('、', ', '),
                    PKG[g['fp']], 'THT' if g['tht'] else 'SMD', g['lcsc'], notes])
with open(os.path.join(out, 'crustose-cpl-pcbway.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['Designator', 'Mid X (mm)', 'Mid Y (mm)', 'Layer', 'Rotation'])
    w.writerows(pos)
print('pcbway: lines', len(groups), 'parts', len(pos), 'missing MPN', missing)
