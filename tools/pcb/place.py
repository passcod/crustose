# Board: x 100..196, y 100..150 (96 x 50 mm), 1 mm corner radius.
BOARD = (100, 100, 196, 150, 1.0)
# Fixed parts: ref -> (x, y, rotation). Inputs on the left edge, outputs on the right,
# power USB-C + LED + button on the top edge, cell holder along the bottom edge.
PLACE = {
    'BT1': (148, 138, 180),       # + pad on the left
    'U7': (110.75, 106.5, 90),    # optical in, opening left; port collar flush with the edge
    'J1': (104.0, 118.5, 270),    # USB-C data, mouth left
    'U5': (187.55, 106.5, 270),   # optical out, opening right
    'J4': (187.3, 119.6, 270),    # RCA: barrel tip flush with the edge (recessed behind a case wall)
    'J2': (146.0, 103.94, 180),   # power-only USB-C, mouth up
    'U4': (127.0, 110.5, 180),
    'J3': (141.0, 124.3, 90),
    'LED1': (163.0, 101.05, 0),   # side-view, lens towards the top edge
    'SW2': (171.5, 103.6, 0),
    'U1': (136.8, 109.5, 0),
    'Y1': (119.8, 104.0, 0),
    'U3': (158.0, 107.0, 0),
    'U6': (174.0, 112.0, 0),
    'Q4': (180.0, 104.0, 0),
    'U2': (170.0, 124.0, 0),
    'Q2': (176.5, 124.0, 0),
    'Q1': (114.0, 125.0, 0),
    'SW1': (134.5, 121.5, 0),
    'LED2': (101.05, 133.7, 90),  # side-view, lens out of the left edge beside the holder's + end
    'D5': (123.0, 123.5, 0),
    'R25': (119.5, 123.75, 0),
    # RP2350 core regulator, copied from the Raspberry Pi RP2350A minimal design R4 (L1, C7, C6, C9, R3 there),
    # rotated 180 degrees with U4: ours = (227 - x, 210.5 - y). Copper in build.py (REG_COPPER).
    'L1': (125.0, 117.7, 180),    # pad 1 (dot, +1V1) at 125.7, VREG_LX at 124.3
    'C19': (125.0, 116.05, 180),  # their C7: +1V1 output cap
    'C14': (125.0, 115.11, 180),  # their C6: VREG_VIN cap
    'C15': (122.8, 115.55, 90),   # their C9: VREG_AVDD cap
    'R10': (122.8, 117.4, 90),    # their R3: VREG_AVDD filter
    'R11': (127.4, 117.9, 90),    # USB 27R series resistors and the pin 54 cap in a row as the minimal design has
    'R12': (128.9, 117.9, 90),    # them (theirs are 0402; ours stay 0603 Basic, so the row is wider)
    'C13': (130.1, 117.9, 90),
    'R13': (131.5, 116.3, 90),
    'D6': (161.5, 113.75, 0),     # Q3 gate drive from J1's VBUS (added after review: fixed, so nothing else moves)
}
# Parts placed next to a pad: ref -> (target ref, pad, rotation, dx, dy).
# dx == 'o' pushes the target dy mm outward from U4's centre.
NEAR = {
    'C16': ('U4', '6', 0, 'o', 1.6),
    'C17': ('U4', '23', 90, 'o', 1.6),
    'C18': ('U4', '39', 0, 'o', 1.6),
    'C7': ('U4', '1', 0, 'o', 1.6),
    'C8': ('U4', '11', 0, 'o', 1.6),
    'C9': ('U4', '20', 90, 'o', 1.6),
    'C10': ('U4', '30', 90, 'o', 1.6),
    'C11': ('U4', '38', 0, 'o', 1.6),
    'C12': ('U4', '45', 0, 'o', 1.6),
    'R14': ('U4', '22', 90, 'o', 1.8),
    'C20': ('Y1', '1', 90, -1.4, -0.8),
    'C21': ('Y1', '3', 90, 1.4, 0.8),
    'R16': ('U4', '14', 0, 'o', 2.5),
    'R15': ('R16', '1', 0, 0, 0),
    'R18': ('U4', '40', 0, 'o', 2.5),
    'R17': ('R18', '1', 0, 0, 0),
    'C22': ('R18', '1', 0, 0, 0),
    'R19': ('LED1', '2', 0, 0, 0),
    'R20': ('Q4', '1', 0, 0, 0),
    'C23': ('U5', '2', 90, 0, 0),
    'C24': ('U6', '5', 0, 0, 0),
    'TP1': ('U6', '4', 0, 0, 0),
    'C25': ('J4', '1', 90, -3.0, 0),
    'R22': ('C25', '1', 90, 0, 0),
    'R21': ('C25', '1', 0, 0, 0),
    'Q5': ('U7', '3', 0, 3.0, 0),
    'R23': ('Q5', '1', 0, 0, 0),
    'R24': ('U7', '3', 90, 0, 0),
    'C26': ('U7', '3', 90, 0, 0),
    'D2': ('J1', 'A6', 90, 4.0, 0),
    'R1': ('J1', 'A5', 0, 0, 0),
    'R2': ('J1', 'B5', 0, 0, 0),
    'D1': ('J1', 'A4', 0, 4.0, 0),
    'C1': ('U1', '4', 0, 0, 0),
    'R5': ('U1', '2', 0, 0, 0),
    'C2': ('U1', '5', 0, 0, 0),
    'Q3': ('U3', '3', 0, 0, 0),
    'D4': ('Q3', '2', 0, 0, 0),
    'R8': ('Q3', '1', 0, 0, 0),
    'C4': ('U3', '3', 0, 0, 0),
    'C5': ('U3', '2', 0, 0, 0),
    'R9': ('U3', '2', 0, 0, 0),
    'C6': ('R9', '2', 0, 0, 0),
    'D3': ('J2', 'A9', 0, 0, 0),
    'D7': ('D3', '2', 0, 0, 0),         # and from J2's
    'R3': ('J2', 'A5', 0, 0, 0),
    'R4': ('J2', 'B5', 0, 0, 0),
    'C3': ('U2', '5', 0, 0, 0),
    'R6': ('U2', '5', 0, 0, 0),
    'R7': ('U2', '2', 0, 0, 0),
    'TP2': ('D1', '2', 0, 0, 0),
    'TP3': ('C1', '1', 0, 0, 0),
    'TP4': ('C4', '1', 0, 0, 0),
    'TP5': ('C2', '1', 0, 0, 0),
    'TP6': ('C6', '1', 0, 0, 0),
    'TP7': ('C19', '1', 0, 0, 0),
    'TP8': ('C6', '2', 0, 0, 0),
}
# Areas nothing auto-placed may use (x0, y0, x1, y1).
KEEPOUT = []

# Rows around U4: (chip, side, inner offset from chip centre to the row's inner courtyard edge,
# 'par' = parts lie along the side / 'perp' = across it, [(ref, chip pin it lines up with)])
U4C = 5.0
ROW_GAP = 0.6  # between courtyards in a row: room for one track
ROWS = [
    ('U4', 'R', U4C, 'par', [('C7', '1'), ('C16', '6'), ('C8', '11')]),
    ('U4', 'T', U4C, 'perp', [('C10', '30'), ('C17', '23'), ('R14', '22'), ('C9', '20'), ('R16', '14'), ('R15', '14')]),
    ('U4', 'L', U4C, 'perp', [('C11', '38'), ('C18', '39'), ('R18', '40'), ('R26', '41'), ('C12', '45')]),
    ('U4', 'L', U4C + 2.7, 'perp', [('R17', '40'), ('C22', '40')]),
]

# Board-only mechanical parts: ref -> (footprint, x, y). Strips beside the holder ends.
MECH = {
    'H1': ('customs:MountingHole_2.7mm_M2.5_Compact', 102.6, 128.5),
    'H2': ('customs:MountingHole_2.7mm_M2.5_Compact', 193.4, 128.5),
    'H3': ('customs:MountingHole_2.7mm_M2.5_Compact', 102.6, 147.5),
    'H4': ('customs:MountingHole_2.7mm_M2.5_Compact', 193.4, 147.5),
    'TH1': ('customs:ToolingHole_JLC_1.152mm', 101.6, 138.0),
    'TH2': ('customs:ToolingHole_JLC_1.152mm', 193.4, 133.0),
    'TH3': ('customs:ToolingHole_JLC_1.152mm', 193.4, 143.0),
}
