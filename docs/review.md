# Design review

Review of the schematic, done 2026-12-13 before ordering (there is no
prototype). It covers:

- every IC pin, checked against its datasheet;
- the calculations behind each part value;
- an ngspice simulation of the power path (`tools/sim/`);
- ERC/DRC with KiCad's library tables in place;
- the RP2350 datasheet and errata, read for what this board relies on;
- a bring-up plan.

Datasheets used: B5819W (CJ, Mar 2015), TP4056 (NanJing Top Power REV 2.4),
XC6206 (Torex), DW01A (Puolop Rev B), AO3401A, HJ8205, RP2350 datasheet
(RP-008373-DS-4).

## Summary

| # | Finding | Severity | Fix | Status |
|---|---|---|---|---|
| H1 | Unplugging USB while running drops +3V3 for up to ~80 ms. The board runs through Q3's body diode until VIN's 10 µF bleeds down. With a low cell and a worst-case LDO, the dip goes under the RP2350's 2.7 V VREG_VIN minimum, which can reset it | Medium | Drive Q3's gate from both VBUS lines through two B5819W, with a 10 kΩ pull-down, instead of from VIN | Done: D6, D7, R8 → 10 k; board rerouted |
| H2 | VBUS_DET (GPIO10) is held low only by 100 kΩ. RP2350-E9 can leave the pad stuck at ~2.2 V after unplug, which reads as "VBUS present" | Medium | R15/R16 100 k → 5.1 k (E9 needs ≤ 8.2 kΩ; 5.1 k is already on the board) | Done |
| H3 | TX_EN_N / RX_EN_N use 100 kΩ pull-ups. Against the RP2350's default pad pull-down (36–113 kΩ), the gate sits at 0.9–1.8 V, so Q4/Q5 are on from reset until firmware drives the pin | Low | R20/R23 100 k → 4.7 k (Basic C25900); F4 stays good practice | Done |
| H4 | The ADC's reference is +3V3. When the LDO drops out at low battery, VBAT_SENSE readings flatten, so firmware can't tell 3.4 V from 3.2 V under load | Low | Firmware rule F2. Hardware: R26, 10 kΩ from +1V1 to GPIO27/ADC1 as a known voltage (F7) | Done |
| S1 | Spec says firmware cuts off at ≈ 3.2 V. VREG_AVDD must stay ≥ 3.135 V and comes from the LDO, so the cutoff must be ≈ 3.45 V or higher | Medium | Spec updated | Done |
| S2 | Charge current is 1100 V / 3 kΩ = 367 mA, not ≈ 400 mA (TP4056 REV 2.4 formula) | Info | Spec updated | Done |
| — | DW01A sees −4 V through R6 (330 Ω, ≈ 10 mA) while a cell is in backwards. That's outside its −0.3 V rating, but current-limited, and LED2 says to pull the cell | Accepted | — | — |

Everything else checks out (sections below).

## Firmware requirements found by the review

- **F1, battery cutoff:** stop bursts and go to the deepest sleep at
  VBAT ≈ 3.45 V, measured at low load. Below that, VREG_AVDD (spec
  3.135–3.63 V) can't be held at burst current. With a typical LDO that
  happens at ≈ 3.24 V; with the worst-case LDO dropout (350 mV at 30 mA)
  at ≈ 3.5 V.
- **F2, battery measurement:** read VBAT_SENSE while the load is low (before
  raising the clock or turning the transmitter on), with GPIO26's digital
  input disabled (RP2350-E9). The ADC reference is +3V3, so readings are only
  valid while the LDO is regulating.
- **F3, E9 on inputs without a strong pull:**
  - GPIO5 (SPDIF_RX) when U7 is not fitted: keep its input disabled, or drive
    it low as an output. Otherwise the pad can sit at ~2.2 V and put U6's I1
    input mid-rail.
  - GPIO10 (VBUS_DET) is now held by 2.55 kΩ (5.1 k ∥ 5.1 k), well under
    E9's 8.2 kΩ, so it reads correctly with its input enabled.
- **F4, transmitter and receiver switches:** drive TX_EN_N and RX_EN_N high
  (off) as outputs early in boot and before any sleep state. Never leave them
  on the default pull-down: that switches Q4/Q5 on, costing ~5 mA. The 4.7 k
  pull-ups (H3) now hold the switches off until then, but against an
  enabled pad pull-down they draw ≈ 50 µA, so disable that pull-down.
- **F5, coax output (J4 not fitted):** set GPIO1 to 12 mA drive. The load is
  ≈ 11.7 mA (240 Ω + 100 Ω ∥ 75 Ω). At the 12 mA V<sub>OH</sub> minimum of
  2.62 V the coax level is 0.40 Vpp, still within S/PDIF's 0.4–0.6 V.
- **F6, charger status:** CHRG_N/STDBY_N need the internal pull-ups (both
  open-drain). With VIN absent, whether TP4056 back-feeds VIN through these
  pins isn't documented. Check at bring-up (step 4), and only enable the
  pull-ups briefly to read them if it does.
- **F7, ADC reference check:** GPIO27/ADC1 sees +1V1 through R26 (core
  regulator, ±3 % in normal mode, ±9 % in its low-power mode). Disable that
  pad's digital input (1.1 V sits between V<sub>IL</sub> and V<sub>IH</sub>)
  and its pulls. Measure it alongside VBAT_SENSE: VBAT ≈ 2 × ADC0 × 1.1 V /
  ADC1, which cancels the +3V3 reference when the LDO is in dropout.

## Pin review

Pin numbers are from the netlist (`tools/build/sch/net.net`), compared with
each datasheet's pin table.

| Part | Pins (number: net) | Datasheet | OK |
|---|---|---|---|
| U1 TP4056 ESOP-8 | 1 TEMP: GND, 2 PROG: R5 3 k, 3 GND, 4 VCC: VIN, 5 BAT: VBAT, 6 STDBY: GPIO9, 7 CHRG: GPIO8, 8 CE: VIN, EP: GND | TEMP grounded disables the NTC check; CE high = enabled; CHRG/STDBY open-drain; 10 µF on VCC and BAT | ✓ |
| U2 DW01A SOT-23-6 | 1 OD: Q2 G1, 2 VM: R7 1 k to P−, 3 OC: Q2 G2, 4 TD: open, 5 VCC: R6 330 Ω from CELL+, C3 100 n, 6 GND: CELL− | Application circuit: R1 100 Ω, C1 0.1 µF, R2 1 kΩ, TD open (internal pull-down) | ✓ |
| Q2 HJ8205 | 1 S1: CELL−, 2/5 D, 3 S2: GND (P−), 4 G2: OC, 6 G1: OD | Discharge FET (OD) has its source on the cell side, charge FET (OC) on P− | ✓ |
| Q1 AO3401A | 1 G: GND, 2 S: VBAT, 3 D: CELL+ | Reverse-polarity P-FET: body diode conducts cell → board, then V<sub>GS</sub> = −V<sub>BAT</sub> turns it on | ✓ |
| Q3 AO3401A | 1 G: Q3_GATE (D6 from VBUS, D7 from J2's VBUS, R8 10 k to GND), 2 S: VSYS, 3 D: VBAT | Body diode VBAT → VSYS; off while either VBUS is present (H1) | ✓ |
| Q4/Q5 AO3401A | G: TX/RX_EN_N, S: +3V3, D: module VCC | High-side switch, 4.7 k pull-up (H3) | ✓ |
| U3 XC6206P332MR SOT-23 | 1 VSS: GND, 2 VOUT, 3 VIN: VSYS | Pin table for SOT-23 ("MR"); 1 µF in and out, ceramic OK | ✓ |
| U6 74LVC1G157 SOT-363 | 1 I1: SPDIF_RX, 2 GND, 3 I0: SPDIF_GEN, 4 Y: SPDIF_TX, 5 VCC, 6 S: MUX_SEL | S low selects I0 | ✓ |
| U5 MP-FCR6842031T | 1 GND, 2 VCC, 3 VIN | Pinout checked when the part was chosen (parts.md) | ✓ |
| U7 MP-FCR6842032R | 1 VOUT, 2 GND, 3 VCC | Same (parts.md) | ✓ |
| D2 SRV05-4 SOT-23-6 | 1 IO1: D−, 2 VN: GND, 3 IO2: D+, 5 VP: VBUS, 4/6 open | Standard SRV05-4 pinout | ✓ |
| D1, D3, D4 B5819W | 1 K, 2 A: D1 VBUS→VIN, D3 VBUS2→VIN, D4 VIN→VSYS | | ✓ |
| D5 / LED2 | CELL− → LED2 (A→K) → D5 (A→K) → R25 470 Ω → CELL+ | Forward-biased only when the cell is in backwards | ✓ |
| Y1 3225 4-pin | 1 XIN, 3 → C21 and R14 1 k → XOUT, 2/4 GND | As the RP2350 minimal design | ✓ |
| U4 RP2354A | Supplies, VREG and USB as the minimal design. QSPI pins open except QSPI_SS → R13 1 k → BOOTSEL. RUN open (internal ~50 kΩ pull-up to IOVDD; the datasheet allows it floating) | | ✓ |

## Calculations

| Item | Calculation | Result |
|---|---|---|
| Charge current | 1100 V / R5 (3 kΩ) | 367 mA; terminates at C/10 ≈ 37 mA |
| Charge time, 3000 mAh | 3000 / 367 + ~1 h of CV | ≈ 9 h from empty |
| USB current while charging | 367 (charge) + ~20 (board) + 0.5 (dividers) mA | ≈ 390 mA, under USB 2.0's 500 mA |
| TP4056 dissipation, worst | (4.65 − 3.0 V) × 0.367 A | 0.61 W (the exposed pad sinks to the GND pour; above 145 °C the TP4056 cuts its own charge current) |
| D1 (VBUS Schottky) | 0.40 A × 0.38 V | 0.15 W, rating 0.5 W |
| LDO dissipation on USB | (4.3 − 3.3 V) × 30 mA (100 mA extreme) | 30 mW (100 mW), rating 250 mW |
| LDO dropout | 75/350 mV typ/max at 30 mA, 250/680 mV at 100 mA | Regulates down to VSYS ≈ 3.38 V typ (3.65 V worst) at 30 mA |
| Crystal load | 15 pF ∥ 15 pF in series = 7.5 pF + 3–5 pF stray | 10.5–12.5 pF against the ABM8-272-T3's 10 pF (Raspberry Pi's values for this crystal) |
| DW01A trip points | Overcharge 4.30 V (TP4056 stops at 4.2), over-discharge 2.50 V, overcurrent 150 mV / (2 × HJ8205 ≈ 28 mΩ) | ≈ 2.7 A; load < 0.1 A |
| Q1 loss, charging | 0.367 A × 85 mΩ (V<sub>GS</sub> −2.5 V worst) | 31 mV |
| VBUS_DET | 5 V × ½, 5.1 k + 5.1 k | 0.49 mA from VBUS only; 2.5 V on a 5 V-tolerant pin (FT pads take 5.5 V with IOVDD up, 3.63 V without) |
| VBAT_SENSE | 4.2 V × ½, 500 kΩ source, 100 nF | 2.1 V max, τ = 50 ms, 2.1 µA drain |
| Coax out | V<sub>th</sub> = 3.3 × 100/340 = 0.97 V, R<sub>th</sub> = 240 ∥ 100 = 70.6 Ω, into 75 Ω | 0.50 Vpp at 70.6 Ω source; 0.40 Vpp at V<sub>OH</sub> min. 100 nF with 75 Ω: corner 21 kHz, far below S/PDIF's 3 MHz+ content |
| LED1 | (3.3 − 1.9 V) / 1 kΩ | 1.4 mA |
| LED2, cell reversed | (V<sub>cell</sub> − 1.9 − 0.7 V) / 470 Ω | 2.3 mA at 3.7 V, 3.4 mA at 4.2 V; plus ≈ 10 mA through DW01A's R6 |

### Power budget

| State | Draw | Basis |
|---|---|---|
| Sleep (deepest POWMAN state, TX off) | ≈ 70 µA | RP2350 P1.7 ≈ 57 µA (datasheet table 1692, incl. flash), DW01A 3, LDO 1, divider 2, TP4056 BAT 1, D4 leakage ≈ 4 (25 °C; ≈ 60 µA at 75 °C) |
| Burst (MCU ~60 MHz, TX on) | ≈ 11 mA typ, 16 mA max | RP2350 ≈ 6 mA (scaled from 11 mA at 150 MHz), TX 5 mA typ / 10 mA max |
| Average (10 s burst every 10 min) | ≈ 0.25 mA typ | Spec's conservative figure is 0.9 mA |

3000 mAh × 85 % usable (cutoff at 3.45 V) gives roughly 4 months
(0.9 mA) to a year (0.25 mA). By then, Li-ion self-discharge (2–3 % a
month) matters as much as the board. The requirement is one week.

## Power-path simulation

ngspice model in `tools/sim/powerpath.cir`. The cases run by
`tools/sim/run.py` are in `tools/sim/results.md`.

The model:
- **Diodes:** B5819W fitted to its datasheet curves.
- **AO3401A:** level-1 MOSFET with V<sub>GS(th)</sub> −0.9 V, 85 mΩ at
  −2.5 V, body diode and gate capacitance.
- **TP4056:** a behavioural current source: 367 mA when VCC > BAT + 0.1 V,
  above UVLO, tapering at 4.2 V.
- **XC6206:** behavioural regulator with typical (2.5 Ω) or worst-case
  (11.7 Ω) dropout resistance.
- **Load:** constant power (the RP2350 core runs from a buck).
- **Cable:** 1 µH and 0.15 Ω.

Results:
- **Unplug while running (H1).**
  - First draft (gate on VIN): VSYS falls to cell − 0.55 V (Q3's body diode) until VIN bleeds
    down through 100 kΩ ∥ the TP4056's ~73 kΩ, which takes ≈ 70–80 ms.
  - The +3V3 low points:

    | Cell | Typical LDO | Worst-case LDO |
    |---|---|---|
    | 3.7 V | 3.01 V | 2.57 V |
    | 3.5 V | 2.80 V | 2.31 V |

    All are under VREG_AVDD's 3.135 V; the worst-case ones also go under
    VREG_VIN's 2.7 V.
  - A smaller pull-down only shortens the dip (10 k: ~17 ms, 1 k: ~2 ms),
    not its depth.
  - As built now (H1), the gate node has only Q3's ~0.7 nF on it and falls in
    microseconds. Q3 takes over at once: +3V3 holds 3.30 V (typical LDO) and
    3.28 V (worst case at a 3.7 V cell).
- **Charging (both gate drives):** no current through Q3 at VBUS 4.75–5.25 V
  with the cell at 3.7 or 4.15 V. With the H1 gate drive, V<sub>GS</sub> =
  V<sub>F</sub>(D1) + V<sub>F</sub>(D4) − V<sub>F</sub>(gate diode) > 0 always,
  so Q3 can't half-turn-on and charge the cell directly.
- **Plug-in:**
  - The hot-plug current peak is 8 A with a cell (14 A without), into C1
    through the cable's 1 µH. That's the usual figure for ceramic input caps.
  - Ringing peaks VIN at 5.7 V and VSYS at 5.4 V with 5.0 V VBUS. XC6206 VIN
    is rated 6.0 V operating, 7.0 V absolute.
  - USB 2.0 allows 10 µF on VBUS. With no cell, the +3V3 rail's ~16 µF also
    charges at plug-in (through the LDO's current limit), so the letter of
    the inrush rule is exceeded. This is common, and hosts tolerate it.
- **Diode leakage on battery:**
  - D4 leaks VSYS → VIN (B5819W: ≈ 4 µA at 25 °C, ≈ 60 µA at 75 °C at 4 V).
  - As built at 75 °C, VIN (Q3's gate) rises to 2.1 V: V<sub>GS</sub> −1.6 V,
    still on, but with less margin.
  - With 10 k on the gate (either drive), it stays ≤ 0.6 V.

## ERC and DRC

- **ERC:** 0 errors, 0 warnings. The 250 warnings reported before were all
  "library not in the current configuration": the docker image had no
  global library tables. `tools/sch.sh` now installs the stock tables and
  runs ERC on the repo copy.
- **DRC with schematic parity:** 0 errors, 0 unconnected, 0 footprint
  errors. Footprints match their libraries. Left as accepted: 8 silkscreen
  warnings (clipped at the board edge and J2's pads) and 1 narrow GND pour
  neck under U4.

## Not covered

- Optical transmitter/receiver signal timing, and USB signal integrity (full
  speed, 12 Mb/s, short tracks with series resistors: low risk).
- Crystal oscillation margin (negative resistance): use Raspberry Pi's values
  and check start-up at bring-up.
- Thermal and EMC beyond the TP4056 estimate.
- Firmware behaviour itself: to be tested on the host (S/PDIF encoder against
  known bitstreams) and on the board.

## Bring-up plan

Use a current-limited bench supply where noted. Test points: TP1
SPDIF_TX, TP2 VBUS, TP3 VIN, TP4 VSYS, TP5 VBAT, TP6 +3V3, TP7 +1V1,
TP8 GND.

0. **Before power:** fit L1 (not assembled by JLC) with its dot on pad 1,
   the +1V1 pad toward R11 (silk dot): without it the RP2354 has no core
   supply. Check LED and diode orientation, and J2 seated. Leave U5 off for
   now.
1. **J2, 5 V at 100 mA limit, no cell.**
   - TP2 ≈ 0 V (J2 doesn't feed VBUS).
   - TP3 ≈ 4.6 V, TP4 ≈ 4.3 V, TP6 3.30 V, TP7 1.10 V.
   - Draw under 30 mA (a blank RP2350 sits in USB boot).
2. **J1 to a PC:** it enumerates as RP2350 boot, since the flash is blank.
   Load firmware by UF2.
3. **Firmware smoke test:**
   - LED and button.
   - VBUS_DET follows J1.
   - CHRG_N/STDBY_N show no cell: both high, or STDBY blinking, per the
     TP4056.
4. **Cell from a bench supply at 3.7 V, 50 mA limit, USB unplugged.**
   - TP5 and TP4 ≈ 3.7 V, TP6 3.30 V.
   - Measure sleep current (target ~0.1 mA).
   - With the RP2350 pull-ups on CHRG_N/STDBY_N, measure TP3 (VIN): if it
     rises above ~0.5 V, TP4056 back-feeds through those pins (F6).
5. **Charging (real cell, USB meter on J1):**
   - About 370 mA plus the board's draw; CHRG_N low.
   - Stops at 4.2 V; STDBY_N low.
6. **Unplug test (H1):** scope TP6 and TP4 while pulling J1 (then J2) with
   the board on a part-charged cell. TP6 should stay at 3.3 V and TP4 drop
   straight to the cell voltage (`tools/sim/results.md`, as-built rows).
7. **Protection** (bench supply as the cell, through the holder):
   - Raise to 4.35 V: charging is cut (DW01A overcharge).
   - Lower to 2.45 V: the board is cut off (over-discharge).
   - Reverse the supply at 3.7 V, 20 mA limit: LED2 lights, nothing else
     draws beyond R6's ~10 mA. Keep it brief.
8. **Optical:** fit U5. Check the S/PDIF waveform on TP1 and play into the
   soundbar.
