"""Crustose v1 schematic. Coordinates are in grid units of 2.54 mm."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from kisch import Libs, Sch

G = 2.54
def g(x, y): return (round(x * G, 3), round(y * G, 3))

OUT = sys.argv[1]
libs = Libs([os.path.join(OUT, '_libs'), os.environ.get('KICAD_SYMBOL_DIR', '/usr/share/kicad/symbols')])
S = Sch(libs, 'crustose', 'Crustose — USB S/PDIF keepalive', paper='A3',
        date='2026-12-11', rev='A', company='passcod',
        comments=['v1 draft, generated; review before layout'])

R0402 = 'Resistor_SMD:R_0402_1005Metric'
R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0402 = 'Capacitor_SMD:C_0402_1005Metric'
C0402W = 'customs:C_0402_1005Metric_RPi'   # RP2350 minimal design's VREG_VIN / output cap pads: VREG_LX copper runs between them
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
SOD123 = 'Diode_SMD:D_SOD-123'
LC = dict(  # JLC/LCSC codes, checked 2026-12-11
    R27='C25190', R33='C25105', R470='C25117', R1k='C11702', R5k1='C25905', R3k='C4211', R10k='C25744', R4k7='C25900',
    R100k='C25741', R1M='C26083', R330='C25104', R0='C21189', R1k0603='C21190',
    R240='C23350', R100='C22775', R22='C23345', R100k0603='C25803',
    C100n='C1525', C4u7='C23733', C15p='C1548', C1u='C52923', C10u0603='C19702',
    C10u0805='C15850', C100n0603='C14663', D='C8598', Q='C15127')

n = {'R': 0, 'C': 0, 'D': 0, 'Q': 0, 'U': 0, 'J': 0, 'TP': 0, 'SW': 0, 'L': 0, 'Y': 0, 'BT': 0, 'LED': 0}
def ref(p):
    n[p] += 1; return '%s%d' % (p, n[p])

def W(*pts): return S.wire(*[g(*p) for p in pts])
def lab(name, x, y, rot=0): S.label(name, g(x, y), rot)
def pwr(name, x, y, rot=0):
    lib = {'VIN': 'Customs:VIN', 'VSYS': 'Customs:VSYS', 'VBAT': 'Customs:VBAT'}.get(name, 'power:' + name)
    return S.power(lib, g(x, y), rot)
def gnd(x, y): return pwr('GND', x, y)
def flag(x, y, rot=0): return S.power('power:PWR_FLAG', g(x, y), rot)
def nc(x, y): S.noconnect(g(x, y))
def txt(s, x, y, **k): S.text(s, g(x, y), **k)
def P(sym, pin):
    x, y = sym[pin]; return (round(x / G, 3), round(y / G, 3))

def R(value, x, y, rot=0, fp=R0402, lcsc=None, dnp=False, side='right'):
    """Resistor; vertical (rot 0) or horizontal (rot 90). Fields beside or above."""
    X, Y = g(x, y)
    if rot in (90, 270): ra, va = (X, Y - 2.2, None), (X, Y + 2.9, None)
    elif side == 'left': ra, va = (X - 2.0, Y - 1.27, 'right'), (X - 2.0, Y + 1.27, 'right')
    else: ra, va = (X + 2.0, Y - 1.27, 'left'), (X + 2.0, Y + 1.27, 'left')
    return S.sym('Device:R', ref('R'), value, X, Y, rot, fp=fp, lcsc=lcsc, dnp=dnp, ref_at=ra, val_at=va)

def C(value, x, y, rot=0, fp=C0402, lcsc=None, dnp=False, side='right'):
    X, Y = g(x, y)
    if rot in (90, 270): ra, va = (X, Y - 2.9, None), (X, Y + 3.3, None)
    elif side == 'left': ra, va = (X - 2.0, Y - 1.27, 'right'), (X - 2.0, Y + 1.27, 'right')
    else: ra, va = (X + 2.0, Y - 1.27, 'left'), (X + 2.0, Y + 1.27, 'left')
    return S.sym('Device:C', ref('C'), value, X, Y, rot, fp=fp, lcsc=lcsc, dnp=dnp, ref_at=ra, val_at=va)

def cap_row(xs, y_top, values, net_end=None):
    """Vertical caps hanging from a rail at y_top, bottoms joined, one GND."""
    caps = [C(v, x, y_top + 1.5, fp=fp, lcsc=l) for x, (v, fp, l) in zip(xs, values)]
    W((min(xs), y_top + 3), (max(xs), y_top + 3))
    return caps

def sym(lib, prefix, value, x, y, rot=0, **k):
    X, Y = g(x, y)
    return S.sym(lib, ref(prefix), value, X, Y, rot, **k)

# =====================================================================
# USB-C input
# =====================================================================
txt('USB-C (data + power)', 14, 12, size=1.6)
J1 = sym('Connector:USB_C_Receptacle_USB2.0_16P', 'J', 'USB-C', 12, 24,
         fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', lcsc='C165948',
         ref_at=(g(4, 12.4)[0], g(4, 12.4)[1], None), val_at=(g(4, 13.4)[0], g(4, 13.4)[1], None))
J1.ref_at = (g(9, 13.6)[0], g(9, 13.6)[1], 'left'); J1.val_at = (g(9, 14.6)[0], g(9, 14.6)[1], 'left')
# VBUS -> D2 -> VIN
W(P(J1, 'A4'), (27, 18))
pwr('VBUS', 21, 16); W((21, 18), (21, 16)); flag(25, 16); W((25, 18), (25, 16))
D2 = sym('Device:D_Schottky', 'D', 'B5819W', 28.5, 18, 180, fp=SOD123, lcsc=LC['D'],
         ref_at=(g(28.5, 16.3)[0], g(28.5, 16.3)[1], None), val_at=(g(28.5, 19.7)[0], g(28.5, 19.7)[1], None))
W(P(D2, 'K'), (33, 18)); pwr('VIN', 33, 18)
# CC pull-downs (CC1 runs further so the lines don't cross)
W(P(J1, 'A5'), (33, 20)); R1 = R('5.1k', 33, 21.5, lcsc=LC['R5k1']); gnd(33, 23)
W(P(J1, 'B5'), (30, 21)); R2 = R('5.1k', 30, 22.5, lcsc=LC['R5k1'], side='left'); gnd(30, 24)
# data pairs
W(P(J1, 'A7'), (20, 23)); W(P(J1, 'B7'), (20, 24)); W((20, 23), (20, 24))
W(P(J1, 'A6'), (19, 25)); W(P(J1, 'B6'), (19, 26)); W((19, 25), (19, 26))
nc(*P(J1, 'A8')); nc(*P(J1, 'B8'))
W(P(J1, 'A1'), (12, 34)); gnd(12, 34); W(P(J1, 'SH'), (9, 34), (16, 34)); flag(16, 34, 180)
# ESD
D1 = sym('Power_Protection:SRV05-4', 'D', 'SRV05-4', 26, 42, lcsc='C85364',
         ref_at=(g(28, 37.5)[0], g(28, 37.5)[1], 'left'), val_at=(g(28, 38.5)[0], g(28, 38.5)[1], 'left'))
W((20, 24), (20, 41), P(D1, 'IO1'))
W((19, 26), (19, 43), P(D1, 'IO2'))
nc(*P(D1, 'IO3')); nc(*P(D1, 'IO4'))
pwr('VBUS', *P(D1, 'VP')); gnd(*P(D1, 'VN'))
W((20, 33), (23, 33)); lab('USB_D-', 23, 33)
W((19, 38), (16, 38)); lab('USB_D+', 16, 38, 180)
txt('ESD at the connector;\n27 Ω series resistors sit\nat the RP2354 (see MCU)', 9, 50, justify='left')

# optional second, power-only USB-C (not fitted)
txt('2nd USB-C, power only, for a charger left\nplugged in. Fitted (HRO TYPE-C-31-M-17).', 6, 57.5, justify='left')
J2 = sym('Connector:USB_C_Receptacle_PowerOnly_6P', 'J', 'USB-C power', 12, 70,
         fp='Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-17', lcsc='C283540')
J2.ref_at = (g(9, 61.4)[0], g(9, 61.4)[1], 'left'); J2.val_at = (g(9, 62.4)[0], g(9, 62.4)[1], 'left')
W(P(J2, 'A9'), (21, 67)); lab('VBUS2', 18, 67)
D3 = sym('Device:D_Schottky', 'D', 'B5819W', 22.5, 67, 180, fp=SOD123, lcsc=LC['D'],
         ref_at=(g(22.5, 65.3)[0], g(22.5, 65.3)[1], None), val_at=(g(22.5, 68.7)[0], g(22.5, 68.7)[1], None))
W(P(D3, 'K'), (26, 67)); pwr('VIN', 26, 67)
W(P(J2, 'A5'), (27, 72)); R('5.1k', 27, 73.5, lcsc=LC['R5k1']); gnd(27, 75)
W(P(J2, 'B5'), (24, 73)); R('5.1k', 24, 74.5, lcsc=LC['R5k1'], side='left'); gnd(24, 76)
W(P(J2, 'A12'), (12, 78)); gnd(12, 78); W(P(J2, 'SH'), (9, 78), (12, 78))

# =====================================================================
# Charger
# =====================================================================
cx, cy = 52, 20
txt('Li-ion charger, 367 mA', cx, 8, size=1.6)
U1 = sym('Battery_Management:TP4056-42-ESOP8', 'U', 'TP4056', cx, cy, lcsc='C16581', fp='Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm',
         ref_at=(g(cx + 1, cy + 6)[0], g(cx + 1, cy + 6)[1], 'left'), val_at=(g(cx + 1, cy + 7)[0], g(cx + 1, cy + 7)[1], 'left'))
pwr('VIN', 44, 12); W((44, 12), (52, 12), P(U1, 'V_{CC}')); flag(49, 12)
C1 = C('10u', 47, 13.5, fp=C0805, lcsc=LC['C10u0805']); gnd(47, 15)
W(P(U1, 'CE'), (44, 18), (44, 12))
W(P(U1, '~{CHRG}'), (46, 20))
lab('CHRG_N', 46, 20, 180)
W(P(U1, '~{STDBY}'), (46, 21)); lab('STDBY_N', 46, 21, 180)
W(P(U1, 'PROG'), (59, 21)); R('3k', 59, 22.5, fp=R0603, lcsc=LC['R3k']); gnd(59, 24)
W(P(U1, 'TEMP'), (62, 20), (62, 24)); gnd(62, 24)
W(P(U1, 'GND'), (52, 26)); W(P(U1, 'EPAD'), (51, 26), (52, 26)); gnd(52, 26)
W(P(U1, 'BAT'), (66, 18)); pwr('VBAT', 66, 18)
C('10u', 64, 19.5, fp=C0805, lcsc=LC['C10u0805']); gnd(64, 21)
txt('PROG 3k → 1100 V / 3k = 367 mA\nTEMP tied low: no NTC', cx + 5, 28, justify='left')

# =====================================================================
# Cell, protection, reverse-polarity
# =====================================================================
px, py = 36, 56
txt('18650 cell: protection + reverse-insertion', px + 13, py - 3, size=1.6)
BT1 = sym('Device:Battery_Cell', 'BT', '18650', px, py + 6, fp='customs:BatteryHolder_MYOUNG_BH-18650-B1BA002', lcsc='C2988620',
          ref_at=(g(px - 1.6, py + 5)[0], g(px - 1.6, py + 5)[1], 'right'), val_at=(g(px - 1.6, py + 6)[0], g(px - 1.6, py + 6)[1], 'right'))
W(P(BT1, '+'), (px, py), (px + 22, py))
Q1 = sym('Transistor_FET:AO3401A', 'Q', 'AO3401A', px + 24, py + 1, 90, lcsc=LC['Q'],
         ref_at=(g(px + 22.5, py + 2.5)[0], g(px + 22.5, py + 2.5)[1], 'right'), val_at=(g(px + 22.5, py + 3.5)[0], g(px + 22.5, py + 3.5)[1], 'right'))
gnd(*P(Q1, 'G'))
W(P(Q1, 'S'), (px + 29, py)); pwr('VBAT', px + 29, py)
R10 = R('330', px + 4, py + 1.5, lcsc=LC['R330'], side='left')
W(P(R10, '2'), (px + 4, py + 5), (px + 8, py + 5)); flag(px + 4, py + 5)
U2 = sym('Battery_Management:DW01A', 'U', 'DW01A', px + 12, py + 6, lcsc='C351410',
         ref_at=(g(px + 12, py + 2.6)[0], g(px + 12, py + 2.6)[1], None), val_at=(g(px + 12, py + 3.6)[0], g(px + 12, py + 3.6)[1], None))
C3 = C('100n', px + 6, py + 6.5, lcsc=LC['C100n'], side='left')
W(P(C3, '2'), (px + 6, py + 13))
W(P(U2, 'GND'), (px + 8, py + 13))
W(P(BT1, '-'), (px, py + 13), (px + 9, py + 13)); flag(px + 2, py + 13); W((px + 2, py + 13), (px + 2, py + 13))
Q2 = sym('Customs:FS8205A', 'Q', 'HJ8205', px + 12, py + 13, lcsc='C20069150',
         ref_at=(g(px + 12, py + 19.2)[0], g(px + 12, py + 19.2)[1], None), val_at=(g(px + 12, py + 20.2)[0], g(px + 12, py + 20.2)[1], None))
W(P(Q2, 'D'), (px + 12, py + 17)); lab('Q2_DRAIN', px + 12, py + 17)
W(P(U2, 'OD'), P(Q2, 'G1')); W(P(U2, 'OC'), P(Q2, 'G2'))
W(P(U2, 'CS'), (px + 18, py + 7))
R11 = R('1k', px + 18, py + 8.5, lcsc=LC['R1k'])
W(P(R11, '2'), (px + 18, py + 13)); W(P(Q2, 'S2'), (px + 18, py + 13)); gnd(px + 18, py + 13)
txt('CELL− side is the protected negative;\nGND (P−) is the board ground.', px + 21, py + 9, justify='left')
lab('CELL+', px + 10, py); lab('CELL-', px + 3, py + 13)

# =====================================================================
# Load sharing + 3.3 V LDO
# =====================================================================
lx, ly = 78, 12
txt('Load sharing (VBUS or cell) and 3.3 V', lx + 14, 6, size=1.6)
pwr('VIN', lx, ly); W((lx, ly), (lx + 2, ly))
D4 = sym('Device:D_Schottky', 'D', 'B5819W', lx + 3.5, ly, 180, fp=SOD123, lcsc=LC['D'],
         ref_at=(g(lx + 3.5, ly - 1.7)[0], g(lx + 3.5, ly - 1.7)[1], None), val_at=(g(lx + 3.5, ly + 1.7)[0], g(lx + 3.5, ly + 1.7)[1], None))
W(P(D4, 'K'), (lx + 20, ly))
pwr('VSYS', lx + 6, ly - 1); W((lx + 6, ly), (lx + 6, ly - 1)); flag(lx + 16, ly - 1); W((lx + 16, ly), (lx + 16, ly - 1))
Q3 = sym('Transistor_FET:AO3401A', 'Q', 'AO3401A', lx + 8, ly + 4, 180, lcsc=LC['Q'],
         ref_at=(g(lx + 5, ly + 3.5)[0], g(lx + 5, ly + 3.5)[1], 'right'), val_at=(g(lx + 5, ly + 4.5)[0], g(lx + 5, ly + 4.5)[1], 'right'))
W(P(Q3, 'S'), (lx + 7, ly))
W(P(Q3, 'D'), (lx + 7, ly + 7)); pwr('VBAT', lx + 7, ly + 7, 180)
W(P(Q3, 'G'), (lx + 12, ly + 4))
R('10k', lx + 12, ly + 5.5, lcsc=LC['R10k']); gnd(lx + 12, ly + 7)
W((lx + 12, ly + 4), (lx + 14, ly + 4)); lab('Q3_GATE', lx + 14, ly + 4)
C('1u', lx + 18, ly + 1.5, lcsc=LC['C1u']); gnd(lx + 18, ly + 3)
U3 = sym('Regulator_Linear:XC6206PxxxMR', 'U', 'XC6206P332MR', lx + 23, ly, lcsc='C5446',
         ref_at=(g(lx + 23, ly - 3.6)[0], g(lx + 23, ly - 3.6)[1], None), val_at=(g(lx + 23, ly - 2.6)[0], g(lx + 23, ly - 2.6)[1], None))
gnd(*P(U3, 'GND'))
W(P(U3, 'VO'), (lx + 29, ly))
C('1u', lx + 27, ly + 1.5, lcsc=LC['C1u']); gnd(lx + 27, ly + 3)
R13 = R('0', lx + 30.5, ly, 90, fp=R0603, lcsc=LC['R0'])
W(P(R13, '2'), (lx + 38, ly)); pwr('+3V3', lx + 34, ly); flag(lx + 38, ly)
C('10u', lx + 36, ly + 1.5, fp=C0603, lcsc=LC['C10u0603']); gnd(lx + 36, ly + 3)
txt('Q3 conducts from the cell when USB is absent;\nwith USB present, VSYS comes through D4.\nGate driven from VBUS, not VIN: VIN\'s 10 µF would\nkeep Q3 off for ~80 ms after unplug.\nR13: 0 Ω patch link.', lx + 2, ly + 11.5, justify='left')

# =====================================================================
# RP2354A
# =====================================================================
mx, my = 100, 62
txt('RP2354A (2 MB in-package flash)', mx, my - 31, size=1.6)
U4 = sym('MCU_RaspberryPi:RP2354A', 'U', 'RP2354A', mx, my, lcsc='C41378174',
         ref_at=(g(mx + 7, my + 19.5)[0], g(mx + 7, my + 19.5)[1], 'left'), val_at=(g(mx + 7, my + 20.5)[0], g(mx + 7, my + 20.5)[1], 'left'))
yb = my - 23  # +3V3 bus
for pin in ('USB_OTP_VDD', 'ADC_AVDD', 'QSPI_IOVDD', 'IOVDD', 'VREG_VIN'):
    x, y = P(U4, pin); W((x, y), (x, yb))
xs = [mx - 15 - 2.5 * i for i in range(8)]
xe = xs[-1] - 2
W((xe, yb), (mx + 1, yb)); pwr('+3V3', xe, yb)
vals = [('100n', C0402, LC['C100n'])] * 7 + [('4.7u', C0402W, LC['C4u7'])]
for x, (v, fp, l) in zip(xs, vals):
    X, Y = g(x, yb + 1.5)
    S.sym('Device:C', ref('C'), v, X, Y, 0, fp=fp, lcsc=l,
          ref_at=(g(x, yb - 2.1)[0], g(x, yb - 2.1)[1], None), val_at=(g(x, yb - 1.1)[0], g(x, yb - 1.1)[1], None))
W((xe, yb + 3), (xs[0], yb + 3)); gnd(xe, yb + 3)
txt('One 100n per IOVDD pin, USB_OTP_VDD + QSPI_IOVDD share one;\n4.7u at VREG_VIN (per RP2350 minimal design)', xe, yb - 4.5, justify='left')
# VREG_AVDD RC filter
R16 = R('33', mx - 9, yb + 1.5, lcsc=LC['R33'], side='left')
W(P(R16, '2'), (mx - 9, my - 18))
W(P(U4, 'VREG_AVDD'), (mx - 9, my - 18))
W((mx - 9, my - 18), (mx - 13, my - 18)); flag(mx - 13, my - 18, 90)
C('4.7u', mx - 12, my - 16.5, lcsc=LC['C4u7'], side='left'); gnd(mx - 12, my - 15)
# core supply
W(P(U4, 'VREG_FB'), (mx + 3, my - 22), (mx + 5, my - 22))
W(P(U4, 'DVDD'), (mx + 5, my - 24))
W(P(U4, 'VREG_LX'), (mx + 2, my - 24))
L1 = S.sym('Device:L', ref('L'), '3.3u', *g(mx + 3.5, my - 24), 270, fp='customs:L_Abracon_AOTA-B201610S_RPi',  # pin 1 (the dot) on +1V1, as in the RP2350 minimal design
           lcsc='C42411119', ref_at=(g(mx + 3.5, my - 26.6)[0], g(mx + 3.5, my - 26.6)[1], None),
           val_at=(g(mx + 3.5, my - 25.6)[0], g(mx + 3.5, my - 25.6)[1], None))
xs1 = [mx + 7.5 + 2.5 * i for i in range(4)]
xe1 = xs1[-1] + 2
W((mx + 5, my - 22), (xe1, my - 22)); pwr('+1V1', xe1, my - 22)
W((xe1, my - 22), (xe1 + 1, my - 22)); flag(xe1 + 1, my - 22, 270)
for x, (v, l) in zip(xs1, [('100n', LC['C100n'])] * 3 + [('4.7u', LC['C4u7'])]):
    X, Y = g(x, my - 20.5)
    S.sym('Device:C', ref('C'), v, X, Y, 0, fp=C0402W if v == '4.7u' else C0402, lcsc=l,
          ref_at=(g(x, my - 17.9)[0], g(x, my - 17.9)[1], None), val_at=(g(x, my - 16.9)[0], g(x, my - 16.9)[1], None))
W((xs1[0], my - 19), (xe1, my - 19)); gnd(xe1, my - 19)
txt('L1 must be the polarity-marked Abracon part,\ndot (pin 1) on +1V1, laid out as the RP2350 minimal design', mx + 9, my - 27.5, justify='left')
# ground
W(P(U4, 'VREG_PGND'), P(U4, 'GND')); W(P(U4, 'GND'), (mx, my + 19)); gnd(mx, my + 19)
# USB
def Rh(value, x, y, below, **k):
    dy = 1.15 if below else -0.87
    return S.sym('Device:R', ref('R'), value, *g(x, y), 90,
                 ref_at=(g(x - 0.15, y + dy)[0], g(x - 0.15, y + dy)[1], 'right'),
                 val_at=(g(x + 0.15, y + dy)[0], g(x + 0.15, y + dy)[1], 'left'), **k)
x, y = P(U4, 'USB_DM'); W((x, y), (x - 1, y), (x - 1, y - 1), (x - 2, y - 1))
R4 = Rh('27', x - 3.5, y - 1, False, fp=R0603, lcsc=LC['R27']); W(P(R4, '1'), (x - 7, y - 1)); lab('USB_D-', x - 7, y - 1, 180)
x, y = P(U4, 'USB_DP'); W((x, y), (x - 1, y), (x - 1, y + 1), (x - 2, y + 1))
R3 = Rh('27', x - 3.5, y + 1, True, fp=R0603, lcsc=LC['R27']); W(P(R3, '1'), (x - 7, y + 1)); lab('USB_D+', x - 7, y + 1, 180)
# RUN
x, y = P(U4, 'RUN'); W((x, y), (x - 2, y)); lab('RUN', x - 2, y, 180)
# BOOTSEL
x, y = P(U4, '~{QSPI_SS}'); W((x, y), (x - 2, y))
R18 = Rh('1k', x - 3.5, y, True, fp=R0402, lcsc=LC['R1k'])
SW2 = sym('Switch:SW_Push', 'SW', 'BOOTSEL', x - 10, y, fp='Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', lcsc='C318884',
          ref_at=(g(x - 10, y + 1.6)[0], g(x - 10, y + 1.6)[1], None), val_at=(g(x - 10, y + 2.6)[0], g(x - 10, y + 2.6)[1], None))
W(P(R18, '1'), P(SW2, '2')); W(P(SW2, '1'), (x - 16, y), (x - 16, y + 1)); gnd(x - 16, y + 1)
for pin in ('QSPI_SCLK', 'QSPI_SD0', 'QSPI_SD1', 'QSPI_SD2', 'QSPI_SD3'): nc(*P(U4, pin))
# crystal
xin = P(U4, 'XIN'); xout = P(U4, 'XOUT')
Y1 = sym('Device:Crystal_GND24', 'Y', '12MHz', mx - 18, xin[1] + 1.5, 270, fp='Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm',
         lcsc='C20625731', desc='ABM8-272-T3 12 MHz, 10 pF, 50 Ω max ESR',
         ref_at=(g(mx - 16.6, xin[1] + 1)[0], g(mx - 16.6, xin[1] + 1)[1], 'left'), val_at=(g(mx - 16.6, xin[1] + 2)[0], g(mx - 16.6, xin[1] + 2)[1], 'left'))
W(P(Y1, '1'), xin); W(P(Y1, '1'), (mx - 22, xin[1]))
C('15p', mx - 22, xin[1] + 1.5, lcsc=LC['C15p'], side='left')
y3 = P(Y1, '3')
W(y3, (y3[0], xout[1]))
C('15p', mx - 18, xout[1] + 1.5, lcsc=LC['C15p'], side='left')
R17 = R('1k', mx - 13.5, xout[1], 90, lcsc=LC['R1k'])
W((y3[0], xout[1]), P(R17, '1')); W(P(R17, '2'), xout)
gy = xout[1] + 3
W((mx - 22, xin[1] + 3), (mx - 22, gy), (mx - 18, gy))
W(P(Y1, 'G'), (P(Y1, 'G')[0], gy)); gnd(P(Y1, 'G')[0], gy)
# SWD
x, y = P(U4, 'SWCLK'); W((x, y), (x - 1, y)); lab('SWCLK', x - 1, y, 180)
x, y = P(U4, 'SWDIO'); W((x, y), (x - 1, y)); lab('SWDIO', x - 1, y, 180)
# GPIO
gp = {0: 'SPDIF_GEN', 1: 'COAX_GEN', 2: 'MUX_SEL', 3: 'TX_EN_N', 4: 'RX_EN_N', 5: 'SPDIF_RX', 6: 'LED', 7: 'BTN',
      8: 'CHRG_N', 9: 'STDBY_N', 12: 'UART_TX', 13: 'UART_RX'}
for i in range(30):
    name = 'GPIO%d' % i if i < 26 else 'GPIO%d/ADC%d' % (i, i - 26)
    x, y = P(U4, name)
    if i in gp: W((x, y), (x + 2, y)); lab(gp[i], x + 2, y)
    elif i in (10, 26, 27): pass
    else: nc(x, y)
# VBUS detect divider on GPIO10
x, y = P(U4, 'GPIO10'); W((x, y), (mx + 24, y)); lab('VBUS_DET', x + 2, y)
R('5.1k', mx + 24, y - 1.5, lcsc=LC['R5k1']); pwr('VBUS', mx + 24, y - 3)
R('5.1k', mx + 24, y + 1.5, lcsc=LC['R5k1']); gnd(mx + 24, y + 3)
# battery sense on GPIO26/ADC0
x, y = P(U4, 'GPIO26/ADC0'); W((x, y), (mx + 26, y)); lab('VBAT_SENSE', x + 2, y)
R('1M', mx + 24, y - 1.5, lcsc=LC['R1M']); pwr('VBAT', mx + 24, y - 3)
R('1M', mx + 24, y + 1.5, lcsc=LC['R1M'], side='left'); gnd(mx + 24, y + 3)
C('100n', mx + 26, y + 1.5, lcsc=LC['C100n']); gnd(mx + 26, y + 3)
txt('ADC: disable the pad digital input (RP2350-E9).\nDivider draws ≈2 µA.', mx + 13, y + 6.5, justify='left')

# =====================================================================
# Debug header, button, LED
# =====================================================================
dx, dy = 22, 98
txt('Debug / UART: 0.1" header, not fitted', dx - 2, dy - 6, size=1.27)
J3 = sym('Connector_Generic:Conn_01x06', 'J', 'Debug', dx, dy, fp='Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical', dnp=True,
         ref_at=(g(dx - 1, dy - 3.6)[0], g(dx - 1, dy - 3.6)[1], None), val_at=(g(dx - 1, dy + 4.6)[0], g(dx - 1, dy + 4.6)[1], None))
for pin, name in zip('123456', ['SWCLK', 'SWDIO', 'RUN', 'UART_TX', 'UART_RX', 'GND']):
    x, y = P(J3, pin)
    if name == 'GND': W((x, y), (x - 2, y), (x - 2, y + 1)); gnd(x - 2, y + 1)
    else: W((x, y), (x - 2, y)); lab(name, x - 2, y, 180)

bx, by = 32, 92
txt('User button and status LED', bx + 4, by - 4, size=1.27)
lab('BTN', bx, by, 180)
SW1 = sym('Switch:SW_Push', 'SW', 'USER', bx + 5, by, fp='Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', lcsc='C318884',
          ref_at=(g(bx + 5, by - 2.2)[0], g(bx + 5, by - 2.2)[1], None), val_at=(g(bx + 5, by + 1.6)[0], g(bx + 5, by + 1.6)[1], None))
W((bx, by), P(SW1, '1'))
W(P(SW1, '2'), (bx + 13, by), (bx + 13, by + 1)); gnd(bx + 13, by + 1)
lab('LED', bx, by + 5, 180); 
R19 = R('1k', bx + 2.5, by + 5, 90, lcsc=LC['R1k'])
W((bx, by + 5), P(R19, '1'))
LED1 = sym('Device:LED', 'LED', 'red', bx + 7.5, by + 5, 180, fp='customs:LED_LiteOn_LTST-S270KRKT_SideView', lcsc='C125114',
           ref_at=(g(bx + 7.5, by + 3.3)[0], g(bx + 7.5, by + 3.3)[1], None), val_at=(g(bx + 7.5, by + 6.7)[0], g(bx + 7.5, by + 6.7)[1], None))
W(P(R19, '2'), P(LED1, 'A')); W(P(LED1, 'K'), (bx + 13, by + 5), (bx + 13, by + 6)); gnd(bx + 13, by + 6)
txt('LED off by default; low-battery blink only.', bx, by + 9, justify='left')

# =====================================================================
# S/PDIF out
# =====================================================================
ax, ay = 136, 14
txt('S/PDIF out', ax + 4, ay - 5, size=1.6)
Q4 = sym('Transistor_FET:AO3401A', 'Q', 'AO3401A', ax + 6, ay + 3, 270, lcsc=LC['Q'],
         ref_at=(g(ax + 6, ay + 5.4)[0], g(ax + 6, ay + 5.4)[1], None), val_at=(g(ax + 6, ay + 6.4)[0], g(ax + 6, ay + 6.4)[1], None))
R20 = R('4.7k', ax + 4, ay + 2.5, lcsc=LC['R4k7'], side='left')
W(P(Q4, 'G'), (ax + 4, ay + 1)); W(P(Q4, 'G'), (ax + 9, ay + 1)); lab('TX_EN_N', ax + 9, ay + 1)
W(P(Q4, 'S'), (ax - 1, ay + 4))
pwr('+3V3', ax - 1, ay + 4)
U5 = sym('Customs:MP-FCR6842031T', 'U', 'MP-FCR6842031T', ax + 13, ay + 10, fp='customs:Toslink_TX_Multicomp_MP-FCR6842031T',
         ref_at=(g(ax + 13, ay + 16)[0], g(ax + 13, ay + 16)[1], None), val_at=(g(ax + 13, ay + 17)[0], g(ax + 13, ay + 17)[1], None))
W(P(Q4, 'D'), (ax + 13, ay + 4), P(U5, 'VCC'))
W((ax + 13, ay + 4), (ax + 16, ay + 4)); C('100n', ax + 16, ay + 5.5, lcsc=LC['C100n']); gnd(ax + 16, ay + 7)
flag(ax + 10, ay + 4)
gnd(*P(U5, 'GND'))
# signal path
W(P(U5, 'VIN'), (ax + 3, ay + 10))
lab('SPDIF_TX', ax + 6, ay + 10)
S.sym('Connector:TestPoint', ref('TP'), 'SPDIF', *g(ax + 3, ay + 10), 0, fp='TestPoint:TestPoint_Pad_D1.5mm',
      ref_at=(g(ax + 2.5, ay + 7.6)[0], g(ax + 2.5, ay + 7.6)[1], 'right'), val_at=(g(ax + 2.5, ay + 8.6)[0], g(ax + 2.5, ay + 8.6)[1], 'right'))
U6 = sym('Customs:74LVC1G157', 'U', '74LVC1G157', ax - 1, ay + 18, lcsc='C135822',
         ref_at=(g(ax - 1, ay + 24)[0], g(ax - 1, ay + 24)[1], None), val_at=(g(ax - 1, ay + 25)[0], g(ax - 1, ay + 25)[1], None))
W(P(U6, 'Y'), (ax + 5, ay + 18), (ax + 5, ay + 10))
for pin, name in (('I0', 'SPDIF_GEN'), ('I1', 'SPDIF_RX'), ('S', 'MUX_SEL')):
    x, y = P(U6, pin); W((x, y), (x - 2, y)); lab(name, x - 2, y, 180)
x, y = P(U6, 'VCC'); W((x, y), (x, y - 3), (x + 4, y - 3)); pwr('+3V3', x, y - 3)
C('100n', x + 4, y - 1.5, lcsc=LC['C100n'], side='left'); gnd(x + 4, y)
gnd(*P(U6, 'GND'))
txt('MUX_SEL low (reset default,\npad pull-down): generated.\nHigh: optical in.', ax - 9, ay + 27.5, justify='left')
# coax (optional)
lab('COAX_GEN', ax + 6, ay + 22, 180)
R('240', ax + 7.5, ay + 22, 90, fp=R0603, lcsc=LC['R240'])
W((ax + 9, ay + 22), (ax + 14, ay + 22))
R('100', ax + 11, ay + 23.5, fp=R0603, lcsc=LC['R100']); gnd(ax + 11, ay + 25)
C('100n', ax + 15.5, ay + 22, 90, fp=C0603, lcsc=LC['C100n0603'])
J4 = sym('Connector:Conn_Coaxial', 'J', 'RCJ-017', ax + 19, ay + 22, fp='customs:RCA_SameSky_RCJ-01x_Horizontal', lcsc='C22359757', dnp=True,
         ref_at=(g(ax + 19, ay + 19.4)[0], g(ax + 19, ay + 19.4)[1], None), val_at=(g(ax + 19, ay + 20.4)[0], g(ax + 19, ay + 20.4)[1], None))
gnd(*P(J4, 'Ext'))
txt('Coax out (RCA jack not fitted): own GPIO,\nheld low unless enabled.\n240/100 Ω → ≈0.5 Vpp into 75 Ω.', ax + 5, ay + 28.5, justify='left')
txt('U5: hand-soldered (element14 3712055).\nSPDIF held low while Q4 is off.', ax + 5, ay + 32, justify='left')

# optical in (optional)
rx, ry = 131, 54
txt('Optical in: U7 not fitted (hand-solder).\nWithout it, firmware drives GPIO5\nlow (RP2350-E9).', rx - 1, ry + 21, justify='left')
Q5 = sym('Transistor_FET:AO3401A', 'Q', 'AO3401A', rx + 6, ry + 3, 270, lcsc=LC['Q'],
         ref_at=(g(rx + 6, ry + 5.4)[0], g(rx + 6, ry + 5.4)[1], None), val_at=(g(rx + 6, ry + 6.4)[0], g(rx + 6, ry + 6.4)[1], None))
R('4.7k', rx + 4, ry + 2.5, lcsc=LC['R4k7'], side='left')
W(P(Q5, 'G'), (rx + 4, ry + 1)); W(P(Q5, 'G'), (rx + 9, ry + 1)); lab('RX_EN_N', rx + 9, ry + 1)
W(P(Q5, 'S'), (rx - 1, ry + 4))
pwr('+3V3', rx - 1, ry + 4)
W(P(Q5, 'D'), (rx + 9, ry + 4))
R('22', rx + 10.5, ry + 4, 90, fp=R0603, lcsc=LC['R22'])
U7 = sym('Customs:Toslink_RX', 'U', 'MP-FCR6842032R', rx + 16, ry + 12, fp='customs:Toslink_RX_Multicomp_MP-FCR6842032R', dnp=True,
         ref_at=(g(rx + 16, ry + 18)[0], g(rx + 16, ry + 18)[1], None), val_at=(g(rx + 16, ry + 19)[0], g(rx + 16, ry + 19)[1], None))
W((rx + 12, ry + 4), (rx + 16, ry + 4), P(U7, 'VCC'))
C('100n', rx + 14, ry + 5.5, lcsc=LC['C100n'], side='left'); gnd(rx + 14, ry + 7)
flag(rx + 16, ry + 4)
gnd(*P(U7, 'GND'))
x, y = P(U7, 'VOUT'); W((x, y), (x + 2, y)); lab('SPDIF_RX', x + 2, y)

# reverse-insertion warning LED, straight across the holder contacts
wy = py + 24
txt('Backwards-cell warning: lights only if the cell is reversed (fed\nby the cell itself). Place next to the holder. In normal use\nD5 blocks the reverse voltage (the LED is only rated 5 V).', px, wy + 4.5, justify='left')
lab('CELL+', px, wy, 180)
R_w = R('470', px + 3.5, wy, 90, lcsc=LC['R470'])
W((px, wy), P(R_w, '1'))
D5 = sym('Device:D', 'D', '1N4148W', px + 8.5, wy, fp=SOD123, lcsc='C81598',
         ref_at=(g(px + 8.5, wy - 1.7)[0], g(px + 8.5, wy - 1.7)[1], None), val_at=(g(px + 8.5, wy + 1.7)[0], g(px + 8.5, wy + 1.7)[1], None))
LED2 = sym('Device:LED', 'LED', 'red', px + 13.5, wy, fp='customs:LED_LiteOn_LTST-S270KRKT_SideView', lcsc='C125114',
           ref_at=(g(px + 13.5, wy - 1.7)[0], g(px + 13.5, wy - 1.7)[1], None), val_at=(g(px + 13.5, wy + 1.7)[0], g(px + 13.5, wy + 1.7)[1], None))
W(P(R_w, '2'), P(D5, 'K')); W(P(D5, 'A'), P(LED2, 'K')); W(P(LED2, 'A'), (px + 18, wy)); lab('CELL-', px + 18, wy)

# =====================================================================
# Test points
# =====================================================================
tx, ty = 96, 104
txt('Test points', tx + 8, ty - 4.5, size=1.27)
for i, net in enumerate(['VBUS', 'VIN', 'VSYS', 'VBAT', '+3V3', '+1V1', 'GND']):
    x = tx + 3 * i
    S.sym('Connector:TestPoint', ref('TP'), net, *g(x, ty), 0, fp='TestPoint:TestPoint_Pad_D1.5mm',
          ref_at=(g(x + 0.4, ty - 2.4)[0], g(x + 0.4, ty - 2.4)[1], 'left'), val_at=(g(x + 0.4, ty - 1.4)[0], g(x + 0.4, ty - 1.4)[1], 'left'))
    if net == 'GND': gnd(x, ty)
    else: W((x, ty), (x, ty + 1)); pwr(net, x, ty + 1, 180)

# =====================================================================
# Added after review (kept last so earlier references keep their numbers)
# =====================================================================
# Q3 gate drive from either USB connector's VBUS
qx, qy = 42, 36
txt('Q3 gate: high while either USB is present', qx, qy - 4, justify='left')
pwr('VBUS', qx, qy); W((qx, qy), (qx + 2, qy))
D6 = sym('Device:D_Schottky', 'D', 'B5819W', qx + 3.5, qy, 180, fp=SOD123, lcsc=LC['D'],
         ref_at=(g(qx + 3.5, qy - 1.7)[0], g(qx + 3.5, qy - 1.7)[1], None), val_at=(g(qx + 3.5, qy + 1.2)[0], g(qx + 3.5, qy + 1.2)[1], None))
W(P(D6, 'K'), (qx + 8, qy)); lab('Q3_GATE', qx + 8, qy)
lab('VBUS2', qx, qy + 4, 180); W((qx, qy + 4), P(D7 := sym('Device:D_Schottky', 'D', 'B5819W', qx + 3.5, qy + 4, 180, fp=SOD123, lcsc=LC['D'],
         ref_at=(g(qx + 3.5, qy + 2.8)[0], g(qx + 3.5, qy + 2.8)[1], None), val_at=(g(qx + 3.5, qy + 5.7)[0], g(qx + 3.5, qy + 5.7)[1], None)), 'A'))
W(P(D7, 'K'), (qx + 8, qy + 4), (qx + 8, qy))
# +1V1 on GPIO27/ADC1 as a known voltage for the ADC (its reference is +3V3)
x, y = P(U4, 'GPIO27/ADC1'); W((x, y), (x + 2, y)); lab('VREF_1V1', x + 2, y)
pwr('+1V1', qx + 12, qy - 1)
R('10k', qx + 12, qy + 0.5, lcsc=LC['R10k'])
W((qx + 12, qy + 2), (qx + 12, qy + 3), (qx + 15, qy + 3)); lab('VREF_1V1', qx + 15, qy + 3)
txt('R26: +1V1 (±3%) on ADC1, a known\nvoltage for when +3V3 sags', qx, qy + 8, justify='left')

S.write(os.path.join(OUT, 'crustose.kicad_sch'))
import json
json.dump([[sorted(nm), sorted(map(list, gr))] for nm, gr in S.expected_nets()], open(os.path.join(OUT, '_expected.json'), 'w'))
print('symbols', len([s for s in S.syms if not s.ref.startswith('#')]), 'wires', len(S.wires))
