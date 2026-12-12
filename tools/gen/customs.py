"""Project symbol library (Customs), following tamanu-iti-hat AGENTS.md:
body stroke 0 / fill background, pin length 2.54, fonts 1.27, pins in
<NAME>_0_0, graphics in <NAME>_1_1, Reference below body with Value under it,
stacked supply pins with only one visible, no-connect pins hidden."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__) + '/..')
from sexp import parse, find, first, unq
from kisch import dump, q, num

def font(): return '(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t)'

def prop(n, v, x, y, hide=False, justify=None):
    h = '\n\t\t\t(hide yes)' if hide else ''
    j = '\n\t\t\t\t(justify %s)' % justify if justify else ''
    return ('\t\t(property %s %s\n\t\t\t(at %s %s 0)%s\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
            '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)%s\n\t\t\t)\n\t\t)') % (q(n), q(v), num(x), num(y), h, j)

def pin(num_, name, typ, x, y, rot, hide=False):
    h = '\n\t\t\t\t(hide yes)' if hide else ''
    return ('\t\t\t(pin %s line\n\t\t\t\t(at %s %s %d)\n\t\t\t\t(length 2.54)%s\n'
            '\t\t\t\t(name %s\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n'
            '\t\t\t\t(number %s\n\t\t\t\t\t(effects\n\t\t\t\t\t\t(font\n\t\t\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t\t)\n\t\t\t\t\t)\n\t\t\t\t)\n\t\t\t)') % (
        typ, num(x), num(y), rot, h, q(name), q(num_))

def box_symbol(name, w, h, pins, fp, ds, desc, kw, ref='U', value=None):
    """pins: list of (side, pos, num, name, type, hide). side in L,R,T,B;
    pos is the coordinate along that side (y for L/R, x for T/B)."""
    x0, y0 = w / 2, h / 2
    P = []
    for side, pos, n, nm, typ, hide in pins:
        if side == 'L': P.append(pin(n, nm, typ, -x0 - 2.54, pos, 0, hide))
        if side == 'R': P.append(pin(n, nm, typ, x0 + 2.54, pos, 180, hide))
        if side == 'T': P.append(pin(n, nm, typ, pos, y0 + 2.54, 270, hide))
        if side == 'B': P.append(pin(n, nm, typ, pos, -y0 - 2.54, 90, hide))
    s = ['\t(symbol %s' % q(name),
         '\t\t(pin_names\n\t\t\t(offset 1.016)\n\t\t)',
         '\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n\t\t(in_pos_files yes)\n\t\t(duplicate_pin_numbers_are_jumpers no)',
         prop('Reference', ref, 0, -y0 - 5.08),
         prop('Value', value or name, 0, -y0 - 7.62),
         prop('Footprint', fp, 0, 0, hide=True),
         prop('Datasheet', ds, 0, 0, hide=True),
         prop('Description', desc, 0, 0, hide=True),
         prop('ki_keywords', kw, 0, 0, hide=True),
         '\t\t(symbol %s\n%s\n\t\t)' % (q(name + '_0_0'), '\n'.join(P)),
         ('\t\t(symbol %s\n\t\t\t(rectangle\n\t\t\t\t(start %s %s)\n\t\t\t\t(end %s %s)\n\t\t\t\t(stroke\n\t\t\t\t\t(width 0)\n'
          '\t\t\t\t\t(type default)\n\t\t\t\t)\n\t\t\t\t(fill\n\t\t\t\t\t(type background)\n\t\t\t\t)\n\t\t\t)\n\t\t)') % (
             q(name + '_1_1'), num(-x0), num(y0), num(x0), num(-y0)),
         '\t\t(embedded_fonts no)\n\t)']
    return '\n'.join(s)

def power_clone(src_lib, src, name):
    root = parse(open(src_lib).read())[0]
    s = {unq(x[1]): x for x in find(root, 'symbol')}[src]
    t = dump(s, 1)
    t = t.replace('"%s"' % src, '"%s"' % name).replace('"%s_' % src, '"%s_' % name)
    t = t.replace('Power symbol creates a global label with name \\"%s\\"' % src,
                  'Power symbol creates a global label with name \\"%s\\"' % name)
    return '\t' + t

def build(kicad_symbols, out):
    parts = []
    for n in ('VIN', 'VSYS', 'VBAT'):
        parts.append(power_clone(os.path.join(kicad_symbols, 'power.kicad_sym'), 'VBUS', n))
    # FS8205A (TECH PUBLIC, LCSC C2830320), SOT-23-6. From the TECH PUBLIC
    # FS8205A datasheet page 1 package drawing: pin-1 dot at S1, front row
    # 1 S1, 2 D1/D2, 3 S2; back row 4 G2, 5 D1/D2, 6 G1.
    parts.append(box_symbol('FS8205A', 10.16, 10.16, [
        ('L', 0, '1', 'S1', 'passive', False),
        ('R', 0, '3', 'S2', 'passive', False),
        ('T', -2.54, '6', 'G1', 'input', False),
        ('T', 2.54, '4', 'G2', 'input', False),
        ('B', 0, '2', 'D', 'passive', False),
        ('B', 0, '5', 'D', 'passive', True),
    ], 'Package_TO_SOT_SMD:SOT-23-6', '', 'Dual N-channel MOSFET, 20 V, common drain (pins 2 and 5), Li-ion protection switch. Pinout 1 S1, 2/5 D, 3 S2, 4 G2, 6 G1, the same in the Hongjiacheng HJ8205 (LCSC C20069150, fitted) and TECH PUBLIC FS8205A (C2830320) datasheets.',
        'MOSFET dual N common drain 8205 battery protection', ref='Q'))
    # 74LVC1G157 single 2:1 mux, Nexperia data sheet Rev. 12 (15 August 2023),
    # table 3, SOT363-2 (TSSOP6): 1 I1, 2 GND, 3 I0, 4 Y, 5 VCC, 6 S.
    parts.append(box_symbol('74LVC1G157', 10.16, 10.16, [
        ('L', 2.54, '3', 'I0', 'input', False),
        ('L', 0, '1', 'I1', 'input', False),
        ('L', -2.54, '6', 'S', 'input', False),
        ('R', 0, '4', 'Y', 'output', False),
        ('T', 0, '5', 'VCC', 'power_in', False),
        ('B', 0, '2', 'GND', 'power_in', False),
    ], 'Package_TO_SOT_SMD:SOT-363_SC-70-6', 'https://assets.nexperia.com/documents/data-sheet/74LVC1G157.pdf',
        'Single 2-input multiplexer, Y = S ? I1 : I0 (Nexperia 74LVC1G157GW, SOT363-2 / TSSOP6)', 'mux multiplexer 2:1 LVC', ref='U'))
    # Optical (TOSLINK) transmitter, Multicomp Pro MP-FCR6842031T datasheet 21/04/22 V1.0:
    # 1 GND, 2 Vcc, 3 Vin.
    parts.append(box_symbol('MP-FCR6842031T', 10.16, 10.16, [
        ('L', 0, '3', 'VIN', 'input', False),
        ('T', 0, '2', 'VCC', 'power_in', False),
        ('B', 0, '1', 'GND', 'power_in', False),
    ], 'customs:Toslink_TX_Multicomp_MP-FCR6842031T', '',
        'Optical (TOSLINK) transmitter jack, 2.7-5.5 V, TTL input, 16 Mb/s', 'TOSLINK optical SPDIF transmitter', ref='U'))
    # Optical receiver: Multicomp Pro MP-FCR6842032R (Cliff FCR6842032R datasheet v1.1, 24-05-2021):
    # 1 Vout, 2 GND, 3 Vcc.
    parts.append(box_symbol('Toslink_RX', 10.16, 10.16, [
        ('R', 0, '1', 'VOUT', 'output', False),
        ('T', 0, '3', 'VCC', 'power_in', False),
        ('B', 0, '2', 'GND', 'power_in', False),
    ], 'customs:Toslink_RX_Multicomp_MP-FCR6842032R', '', 'Optical (TOSLINK) receiver jack, 2.7-5.5 V, 16 Mb/s (Multicomp Pro MP-FCR6842032R)', 'TOSLINK optical SPDIF receiver', ref='U'))
    with open(out, 'w') as f:
        f.write('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "kicad_symbol_editor")\n\t(generator_version "10.0")\n')
        f.write('\n'.join(parts))
        f.write('\n)\n')

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
