#!/usr/bin/env python3
"""Run the power-path cases in powerpath.cir with ngspice and print a table.
Usage: python3 tools/sim/run.py   (needs ngspice on the PATH)"""
import os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = open(os.path.join(HERE, 'powerpath.cir')).read()

def run(**p):
    if p.get('fix') == 1: p.setdefault('rdet', '6k')  # as built: VBUS_DET 3k + 3k
    net = BASE
    for k, v in p.items():
        if k in ('tend', 'tfrom'): continue
        net, n = re.subn(rf'(\.param .*?\b{k}=)\S+', rf'\g<1>{v}', net, count=1)
        assert n, k
    ctl = """
.control
run
meas tran v3min MIN v(v3v3) from=0.5m
meas tran vsysmin MIN v(vsys) from=0.5m
meas tran vinend FIND v(vin) AT={end}
meas tran v3end FIND v(v3v3) AT={end}
meas tran ibusmax MIN i(VBUSSRC)
meas tran vinmax MAX v(vin)
meas tran vsysmax MAX v(vsys)
meas tran iq3 AVG i(VQ3) from={from}
let low = v(v3v3) lt 3.135
let low27 = v(v3v3) lt 2.7
meas tran tlow INTEG low from=0.5m
meas tran tlow27 INTEG low27 from=0.5m
quit
.endc
""".replace('{end}', str(p.get('tend', '0.39'))).replace('{from}', str(p.get('tfrom', '0.5m')))
    net = net.replace('.end\n', ctl + '.end\n')
    with tempfile.NamedTemporaryFile('w', suffix='.cir', delete=False) as f: f.write(net); fn = f.name
    out = subprocess.run(['ngspice', '-b', fn], capture_output=True, text=True).stdout
    os.unlink(fn)
    r = {}
    for k in ('v3min', 'vsysmin', 'vinend', 'v3end', 'ibusmax', 'tlow', 'tlow27', 'vinmax', 'vsysmax', 'iq3'):
        m = re.search(rf'^{k}\s*=\s*(\S+)', out, re.M)
        r[k] = float(m.group(1)) if m else float('nan')
    return r

CASES = [(0, '100k', 'first draft (gate on VIN, 100k)'), (0, '10k', 'gate on VIN, 10k'), (0, '1k', 'gate on VIN, 1k'),
         (1, '10k', 'gate from VBUS via B5819W, 10k'), (1, '10k', 'as built (+ D8 across Q3)')]
def unplug():
    print('## Unplug USB while running from it (cable pulled at 1 ms), load 35 mA at 3.3 V')
    print('| Cell | Q3 gate | LDO dropout | min VSYS | min +3V3 | +3V3 < 3.135 V for | +3V3 < 2.7 V for |')
    print('|---|---|---|---|---|---|---|')
    for vbat in (3.5, 3.7, 4.0):
        for i, (fix, rpd, lab) in enumerate(CASES):
            for rdo, dl in ((2.5, 'typ'), (11.7, 'worst')):
                r = run(vbat=vbat, rpd=rpd, rdo=rdo, fix=fix, d8=int(i == 4), tstop='400m', tend='0.39')
                print(f"| {vbat} V | {lab} | {dl} | {r['vsysmin']:.2f} V | {r['v3min']:.2f} V | {r['tlow']*1e3:.1f} ms | {r['tlow27']*1e3:.1f} ms |")
    sys.stdout.flush()

def slow():
    print('\n## VBUS decays slowly (PC or charger loses mains, cable still in), load 35 mA at 3.3 V')
    print('| VBUS fall | Cell | D8 | LDO dropout | min +3V3 | +3V3 < 3.135 V for |')
    print('|---|---|---|---|---|---|')
    jobs = [(tf, vb, d8, rdo, dl) for tf in ('20m', '200m') for vb in (3.5, 3.7, 3.9) for d8 in (0, 1) for rdo, dl in ((2.5, 'typ'), (11.7, 'worst'))]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(os.cpu_count()) as ex:
        res = list(ex.map(lambda j: run(tfall=j[0], vbat=j[1], d8=j[2], rdo=j[3], fix=1, rpd='10k', tunplug='10', tstop='300m', tend='0.29'), jobs))
    for (tf, vb, d8, _, dl), r in zip(jobs, res):
        print(f"| {tf}s | {vb} V | {'fitted' if d8 else 'none'} | {dl} | {r['v3min']:.2f} V | {r['tlow']*1e3:.0f} ms |")

def plugin():
    print('\n## Plug USB in (5.0 V, 0.15 ohm cable) at 1 ms')
    print('| Case | Q3 gate | peak VBUS current | peak VIN | peak VSYS (LDO input, 6 V max) | +3V3 at 20 ms |')
    print('|---|---|---|---|---|---|')
    for nobat, lab in ((0, 'cell at 3.7 V'), (1, 'no cell')):
        for fix, rpd, gl in (CASES[0], CASES[4]):
            r = run(plugin=1, nobat=nobat, vbat=3.7, fix=fix, rpd=rpd, d8=fix, tstop='20m', tend='0.0199')
            print(f"| {lab} | {gl} | {-r['ibusmax']:.1f} A | {r['vinmax']:.2f} V | {r['vsysmax']:.2f} V | {r['v3end']:.2f} V |")

def leak():
    print('\n## On the cell, no USB: D4 reverse leakage into VIN (steady state after 2 s)')
    print('| D4 leakage | Q3 gate | VIN | +3V3 |')
    print('|---|---|---|---|')
    for isd, lab in (('4u', '4 uA (25 C)'), ('60u', '60 uA (75 C)')):
        for fix, rpd, gl in (CASES[0], CASES[1], CASES[4]):
            r = run(isd=isd, rpd=rpd, fix=fix, d8=fix, tunplug='0.1u', vbat=3.7, tstop='2', tend='1.99')
            print(f"| {lab} | {gl} | {r['vinend']:.2f} V | {r['v3end']:.2f} V |")

def charging():
    print('\n## On USB and charging: current from the cell through Q3 into VSYS (should be ~0)')
    print('| VBUS | Cell | Q3 gate | Q3 current | VSYS |')
    print('|---|---|---|---|---|')
    for vbus in (4.75, 5.0, 5.25):
        for vbat in (3.7, 4.15):
            for fix, rpd, gl in (CASES[0], CASES[4]):
                r = run(vbus=vbus, vbat=vbat, fix=fix, rpd=rpd, d8=fix, tunplug='10', tstop='20m', tend='0.0199', tfrom='0.015')
                print(f"| {vbus} V | {vbat} V | {gl} | {r['iq3']*1e6:.1f} uA | {r['vsysmin']:.2f} V |")

if __name__ == '__main__':
    unplug(); slow(); plugin(); leak(); charging()
