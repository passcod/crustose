#!/usr/bin/env python3
"""Cell fitted either way round, with the charger on or off: what flows through the cell?
Compares Q1 with its gate on GND (first design) and with the Q6 lock-out (as built).
The DW01A's outputs are undefined when it is powered backwards, so both states of its charge FET are run.
Usage: python3 tools/sim/reversed.py   (needs ngspice on the PATH)"""
import os, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
NET = """* cell, Q1 (+ Q6 lock-out), Q2 protection FETs, TP4056
.model PM PMOS(VTO=-0.9 KP=20 LAMBDA=0.01 IS=1e-12)
.model NM NMOS(VTO={vth} KP=20 LAMBDA=0.01 IS=1e-12)
.model N2 NMOS(VTO=0.8 KP=60 LAMBDA=0.01 IS=1e-12)
.model DZ D(IS=1e-14 N=1)
VB a b {vc}
LA {plus} cx 50n
RS cx cp 50m
RN {minus} cn 1m
MQ1 cp g vbat vbat PM W=1 L=1
CG g vbat 650p
C2 vbat 0 10u IC={ic}
RLOAD vbat 0 100k
* TP4056 BAT pin: 37 mA trickle below 2.9 V, 367 mA above, 4.2 V limit; its substrate diode clamps below GND
BCH 0 vbat I={usb}*(V(vbat)<2.9 ? 0.037 : 0.367)*min(1,max(0,(4.2-V(vbat))*50))
DSUB 0 vbat DZ
* Q2: S1 on the cell side (gate OD), S2 on GND (gate OC)
MOD m od cn cn N2 W=1 L=1
MOC m oc 0 0 N2 W=1 L=1
VOD od cn {od}
VOC oc 0 {oc}
RCS cn 0 1e6
{gate}
.tran 2u 60m 0 2u UIC
.control
run
meas tran ipk MAX i(LA)
meas tran ineg MIN i(LA)
meas tran iend AVG i(LA) from=50m to=60m
meas tran vend AVG v(vbat) from=50m to=60m
quit
.endc
.end
"""
def run(rev, usb, oc, od, vc, lock, vth):
    net = NET.format(vth=vth, vc=vc, plus='b' if rev else 'a', minus='a' if rev else 'b', ic=4.2 if usb else 0, usb=usb,
                     od=3.5 * od, oc=3.5 * oc, gate='MQ6 g cp 0 0 NM W=1 L=1\nR27 g vbat 1MEG\nR28 vbat cp 100k' if lock else 'RG g 0 1')
    with tempfile.NamedTemporaryFile('w', suffix='.cir', delete=False) as f: f.write(net)
    out = subprocess.run(['ngspice', '-b', f.name], capture_output=True, text=True).stdout; os.unlink(f.name)
    v = [float(re.search(rf'^{k}\s*=\s*(\S+)', out, re.M).group(1)) for k in ('ipk', 'ineg', 'iend', 'vend')]
    return max(v[0], -v[1]), -v[2], v[3]
def amps(i): return f'{i:.1f} A' if abs(i) >= 1 else f'{i*1e3:.0f} mA' if abs(i) >= 2e-3 else f'{i*1e6:.0f} uA'
CASES = [('reversed, USB on, charge FET on', 1, 1, 1, 1, 3.7), ('reversed, USB on, charge FET off', 1, 1, 0, 1, 3.7),
         ('reversed, no USB, charge FET on', 1, 0, 1, 1, 3.7), ('right way round, USB on', 0, 1, 1, 1, 3.7),
         ('right way round, USB on, 2.4 V, over-discharge tripped', 0, 1, 1, 0, 2.4),
         ('right way round, USB on, 1.5 V, over-discharge tripped', 0, 1, 1, 0, 1.5)]
if __name__ == '__main__':
    jobs = [(c, l, t) for c in CASES for l, t in ((0, 1.0), (1, 0.65), (1, 1.45))]
    with ThreadPoolExecutor(os.cpu_count()) as ex: res = list(ex.map(lambda j: run(*j[0][1:], j[1], j[2]), jobs))
    print('## Cell current by insertion and protector state (positive = charging a correctly fitted cell)')
    print('| Case | Q1 gate | peak | steady | VBAT |\n|---|---|---|---|---|')
    for ((c, *_), l, t), (pk, i, vb) in zip(jobs, res):
        print(f"| {c} | {'Q6 lock-out, Vth %.2f V' % t if l else 'on GND (first design)'} | {amps(pk)} | {amps(i)} | {vb:.2f} V |")
