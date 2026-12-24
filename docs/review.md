# Design review

Two reviews, done before ordering (there is no prototype): the schematic on
2026-12-13, and the whole design and board on 2026-12-21/22, which led to a
new layout. They cover:

- every IC pin, checked against its datasheet;
- the calculations behind each part value;
- an ngspice simulation of the power path (`tools/sim/`);
- ERC/DRC with KiCad's library tables in place;
- the RP2350 datasheet and errata, read for what this board relies on;
- a bring-up plan.

Datasheets used: B5819W (CJ, Mar 2015), TP4056 (NanJing Top Power REV 2.4),
XC6206 (Torex), DW01A (Puolop Rev B), AO3401A, AO3400A, HJ8205, RP2350 datasheet
(RP-008373-DS-4).

## Summary

| # | Finding | Severity | Fix | Status |
|---|---|---|---|---|
| H1 | Unplugging USB while running drops +3V3 for up to ~80 ms. The board runs through Q3's body diode until VIN's 10 µF bleeds down. With a low cell and a worst-case LDO, the dip goes under the RP2350's 2.7 V VREG_VIN minimum, which can reset it | Medium | Drive Q3's gate from both VBUS lines through two B5819W, with a 10 kΩ pull-down, instead of from VIN | Done: D6, D7, R8 → 10 k; board rerouted |
| H2 | VBUS_DET is held low only by 100 kΩ. RP2350-E9 can leave the pad stuck at ~2.2 V after unplug, which reads as "VBUS present" | Medium | R15/R16 100 k → 5.1 k, later 3 k (E9 needs ≤ 8.2 kΩ). E9 affects stepping A2 only and is fixed in A3; JLC's RP2354A is A4, so this is margin | Done |
| H3 | TX_EN_N / RX_EN_N use 100 kΩ pull-ups. Against the RP2350's default pad pull-down (36–113 kΩ), the gate sits at 0.9–1.8 V, so Q4/Q5 are on from reset until firmware drives the pin | Low | R20/R23 100 k → 4.7 k (Basic C25900); F4 stays good practice | Done |
| H4 | The ADC's reference is +3V3. When the LDO drops out at low battery, VBAT_SENSE readings flatten, so firmware can't tell 3.4 V from 3.2 V under load | Low | Firmware rule F2. Hardware: R26, 10 kΩ from +1V1 to GPIO27/ADC1 as a known voltage (F7) | Done |
| S1 | Spec says firmware cuts off at ≈ 3.2 V. VREG_AVDD must stay ≥ 3.135 V and comes from the LDO, so the cutoff must be ≈ 3.45 V or higher | Medium | Spec updated | Done |
| S2 | Charge current is 1100 V / 3 kΩ = 367 mA, not ≈ 400 mA (TP4056 REV 2.4 formula) | Info | Spec updated | Done |
| — | DW01A sees −4 V through R6 (330 Ω, ≈ 10 mA) while a cell is in backwards. That's outside its −0.3 V rating, but current-limited, and LED2 says to pull the cell | Accepted | — | — |

Second review:

| # | Finding | Severity | Fix |
|---|---|---|---|
| A1 | A reversed cell was only blocked with USB unplugged. With USB in, the charger's output held Q1 (gate on GND) on, and the reversed cell sat in series with it: 45 A peak, then 37 mA steady in simulation | High | Q6 (AO3400A), R27 and R28 switch Q1's gate from the cell's own polarity: a reversed cell leaves Q1 off. 79 µA in simulation, USB on or off |
| A2 | H1's fix assumed VBUS vanishes at once. When a charger loses mains with the cable still in, VBUS decays over 20–200 ms, Q3 turns on late and the rail dips through its body diode as before | Medium | D8 (B5819W) across Q3: 0.3 V instead of 0.7–0.8 V |
| A3 | D2's clamp pin was on VBUS. With the board on its cell and the cable in an unpowered PC, D+ could feed VBUS through D2 and VBUS_DET would never see the unplug | Medium | D2's VP on +3V3, and firmware rule F8 |
| A4 | J2's VBUS had no bleed: D3's and D7's leakage could float it, and firmware could not tell J2 from the cell | Low | R29/R30 (3 k/3 k) from J2's VBUS to GPIO18 |
| A5 | About 70 vias sat in or against solder pads (solder wicks away during reflow) | High | New layout: no via in or against a pad |
| A6 | Q2's GND pin, which carries all cell current, had one 0.2 mm track and one via | Medium | Solid into the pour, five vias |
| A7 | GND ran under VREG_LX and L1 on In1; the RP2350 datasheet (6.3.8.1) asks for it cut away | Medium | Cut-out in In1, F.Cu pour kept off the regulator, whose GND joins the plane at its own vias |
| A8 | The stitching script never placed a via: no ring, no grid | Medium | Rewritten |
| A9 | VBUS and the button ran on F.Cu under J2's metal shell | Medium | Only GND under either shell |
| A10 | J1 and J2 sat behind the board-edge position in their drawings; U5/U7 outlines were 2 mm too narrow | Medium | Moved; footprints and models redrawn |
| A11 | The button was the only way to recover a hung chip, and only with a power cycle, which a fitted cell prevents | Low | SW3 (RESET) |
| A12 | VBAT_SENSE's 500 kΩ source against the ADC pad's leakage (up to 1 µA) could read far off | Low | R17/R18 220 k |

Everything else checks out (sections below).

## Firmware requirements found by the review

- **F1, battery cutoff:** stop bursts and go to the deepest sleep at
  VBAT ≈ 3.45 V, measured at low load. Below that, VREG_AVDD (spec
  3.135–3.63 V) can't be held at burst current. With a typical LDO that
  happens at ≈ 3.24 V; with the worst-case LDO dropout (350 mV at 30 mA)
  at ≈ 3.5 V.
- **F2, battery measurement:** read VBAT_SENSE while the load is low (before
  raising the clock or turning the transmitter on), with GPIO26's digital
  input and pulls disabled. Its source is 110 kΩ with 100 nF: wait 100 ms
  after changing the pad, and sample slowly. The ADC reference is +3V3, so readings are only
  valid while the LDO is regulating.
- **F3, E9 on inputs without a strong pull:**
  - GPIO5 (SPDIF_RX) when U7 is not fitted: keep its input disabled, or drive
    it low as an output. Otherwise the pad can sit at ~2.2 V and put U6's I1
    input mid-rail.
  - GPIO13 and GPIO18 (VBUS_DET, VBUS2_DET) are held by 1.5 kΩ (3 k ∥ 3 k),
    well under E9's 8.2 kΩ, so they read correctly with inputs enabled.
  - E9 is an A2-stepping problem, fixed from A3. The rules cost nothing, so
    keep them, but do not chase E9 on an A4 part.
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
  regulator, ±3 % in normal mode, ±9 % in its low-power mode). ±3 % of 3.45 V
  is 0.1 V, so calibrate it once per board against a meter. Disable that
  pad's digital input (1.1 V sits between V<sub>IL</sub> and V<sub>IH</sub>)
  and its pulls. Measure it alongside VBAT_SENSE: VBAT ≈ 2 × ADC0 × 1.1 V /
  ADC1, which cancels the +3V3 reference when the LDO is in dropout.
- **F8, unplug detection:** the D+ pull-up can hold up a dead cable. On
  suspend or loss of SOF, drop the pull-up, wait a few ms, then read
  VBUS_DET. VBUS_DET is J1 only; VBUS2_DET is J2. On the cell only if both
  are low.
- **F9, turning the transmitter off:** stop SPDIF_GEN low and set MUX_SEL low
  before turning Q4 off, so no signal pin feeds an unpowered U5.
- **F10, clocks:** clk_sys must stay at or above 52.8 MHz while USB runs
  (RP2350-E12), so 61.44 MHz is fine and anything slower is not. If 44.1 kHz
  is ever added, 107.25 MHz is the nearest PLL setting (11 ppm off).
- **F11, sleep timer:** the low-power oscillator is ±20 % untrimmed: measure
  it against the crystal at boot, or a 10-minute gap can be 12.
- **F12, blank or stuck chip:** USB boot idles at ≈ 7.6 mA and drains a full
  cell in about 16 days, so load firmware before fitting a cell. Charging
  cannot be stopped by firmware (TP4056 CE is tied to VIN).

- **F13, analogue output:**
  - Only power the DAC on USB. To start: drive DAC_RESET_N low, then DAC_EN_N
    low, wait 10 ms, start BCLK and WCLK, release reset, set up over I2C.
  - To stop: mute, power the drivers down, reset low, stop the clocks low,
    then DAC_EN_N high. While it is off, hold every line to it low or as an
    input without a pull-up, or its pins feed the dead supply. The I2C pull-ups
    are on the switched supply for the same reason.
  - Like F4, DAC_EN_N must be driven high early in boot and before sleep.
  - JACK_DET: disable the pad's pulls (the pull-up outside is 1 MΩ). Debounce it,
    and ignore it while audio plays into an empty jack's 47 kΩ.
  - Keep headphone gain at 0 dB or lower: +3V3 comes from a 200 mA regulator.

## Pin review

Pin numbers are from the netlist (`tools/build/sch/net.net`), compared with
each datasheet's pin table.

| Part | Pins (number: net) | Datasheet | OK |
|---|---|---|---|
| U1 TP4056 ESOP-8 | 1 TEMP: GND, 2 PROG: R5 3 k, 3 GND, 4 VCC: VIN, 5 BAT: VBAT, 6 STDBY: GPIO20, 7 CHRG: GPIO19, 8 CE: VIN, EP: GND | TEMP grounded disables the NTC check; CE high = enabled; CHRG/STDBY open-drain; 10 µF on VCC and BAT | ✓ |
| U2 DW01A SOT-23-6 | 1 OD: Q2 G1, 2 VM: R7 1 k to P−, 3 OC: Q2 G2, 4 TD: open, 5 VCC: R6 330 Ω from CELL+, C3 100 n, 6 GND: CELL− | Application circuit: R1 100 Ω, C1 0.1 µF, R2 1 kΩ, TD open (internal pull-down) | ✓ |
| Q2 HJ8205 | 1 S1: CELL−, 2/5 D, 3 S2: GND (P−), 4 G2: OC, 6 G1: OD | Discharge FET (OD) has its source on the cell side, charge FET (OC) on P− | ✓ |
| Q1 AO3401A | 1 G: Q1_GATE, 2 S: VBAT, 3 D: CELL+ | Reverse-polarity P-FET. R27 (1 MΩ) holds it off; Q6 turns it on | ✓ |
| Q6 AO3400A | 1 G: CELL+ (R28, 100 kΩ, from VBAT), 2 S: GND, 3 D: Q1_GATE | On only when the cell is the right way round | ✓ |
| Q3 AO3401A | 1 G: Q3_GATE (D6 from VBUS, D7 from J2's VBUS, R8 10 k to GND), 2 S: VSYS, 3 D: VBAT | Body diode VBAT → VSYS; off while either VBUS is present (H1) | ✓ |
| Q4/Q5 AO3401A | G: TX/RX_EN_N, S: +3V3, D: module VCC | High-side switch, 4.7 k pull-up (H3) | ✓ |
| U3 XC6206P332MR SOT-23 | 1 VSS: GND, 2 VOUT, 3 VIN: VSYS | Pin table for SOT-23 ("MR"); 1 µF in and out, ceramic OK | ✓ |
| U6 74LVC1G157 SOT-363 | 1 I1: SPDIF_RX, 2 GND, 3 I0: SPDIF_GEN, 4 Y: SPDIF_TX, 5 VCC, 6 S: MUX_SEL | S low selects I0 | ✓ |
| U5 MP-FCR6842031T | 1 GND, 2 VCC, 3 VIN | Pinout checked when the part was chosen (parts.md) | ✓ |
| U7 MP-FCR6842032R | 1 VOUT, 2 GND, 3 VCC | Same (parts.md) | ✓ |
| D2 SRV05-4 SOT-23-6 | 1 IO1: D−, 2 VN: GND, 3 IO2: D+, 5 VP: +3V3 (A3), 4/6 open | Standard SRV05-4 pinout | ✓ |
| D1, D3, D4 B5819W | 1 K, 2 A: D1 VBUS→VIN, D3 VBUS2→VIN, D4 VIN→VSYS, D8 VBAT→VSYS | | ✓ |
| D5 / LED2 | CELL− → LED2 (A→K) → D5 (A→K) → R25 470 Ω → CELL+ | Forward-biased only when the cell is in backwards | ✓ |
| Y1 3225 4-pin | 1 XIN, 3 → C21 and R14 1 k → XOUT, 2/4 GND | As the RP2350 minimal design | ✓ |
| U4 RP2354A | Supplies, VREG and USB as the minimal design. QSPI pins open except QSPI_SS → R13 1 k → BOOTSEL. RUN to SW3 and J3 (internal ~50 kΩ pull-up to IOVDD) | | ✓ |
| U8 XC6206P182MR (UMW) | GND, VOUT: 1.8 V, VIN: DAC_3V3 | SOT-23 pads in the same places as Torex's, though UMW numbers them differently; 1 µF in and out | ✓ |
| U9 TLV320DAC3101 | 2 IOVDD, 21/24 SPLVDD/SPRVDD, 28 HPVDD: DAC_3V3; 3 DVDD: 1.8 V; 17 AVDD: DAC_3V3 through 33 Ω; 5 DIN, 6 WCLK, 7 BCLK; 8 MCLK: GND; 9 SDA, 10 SCL; 27 HPL, 30 HPR; 31 RESET; grounds and EP: GND; speaker outputs, AIN, MICBIAS, GPIO1 open | Speaker supplies must not be below AVDD: AVDD hangs off the same rail behind a resistor. Supplies may come up in any order; hold RESET low meanwhile | ✓ |
| Q7 AO3401A | S: +3V3, D: DAC_3V3, G: 10 kΩ from DAC_EN_N | 100 nF gate to drain for a soft start | ✓ |
| D9 SRV05-4 | IO1/IO2: HP_L/HP_R, VP: DAC_3V3, VN: GND | The signal swings 0.65–2.65 V, inside the clamps | ✓ |
| J5 PJ-31060 | S and R2: GND, T: LINE_L, R1: LINE_R, TN: detect | TN rests on T with no plug in | ✓ |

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
| VBUS_DET, VBUS2_DET | 5 V × ½, 3 k + 3 k | 0.83 mA from VBUS only, 4 mW a resistor; 2.5 V on a 5 V-tolerant pin (FT pads take 5.5 V with IOVDD up, 3.63 V without) |
| VBAT_SENSE | 4.2 V × ½, 110 kΩ source, 100 nF | 2.1 V max, τ = 11 ms, 9.5 µA drain at 4.2 V |
| Coax out | V<sub>th</sub> = 3.3 × 100/340 = 0.97 V, R<sub>th</sub> = 240 ∥ 100 = 70.6 Ω, into 75 Ω | 0.50 Vpp at 70.6 Ω source; 0.40 Vpp at V<sub>OH</sub> min. 100 nF with 75 Ω: corner 21 kHz, far below S/PDIF's 3 MHz+ content |
| LED1 | (3.3 − 1.9 V) / 1 kΩ | 1.4 mA |
| DAC, full-scale sine into 2 × 16 Ω | 0.707 V<sub>rms</sub> → 1 V peak; 2 × 1 V / (π × 16 Ω) + ≈ 10 mA | ≈ 50 mA from +3V3; with the rest of the board ≈ 100 mA, U3 dissipates ≈ 100 mW of 250 mW |
| USB current, charging and playing | 390 + 50 mA | ≈ 440 mA, under USB 2.0's 500 mA |
| DAC supply ramp | (gate plateau ≈ 2.2 V / 10 kΩ) / 100 nF = 2.2 V/ms, into 17 µF | ≈ 1.5 ms, ≈ 37 mA |
| Output corner | 1 / (2π × 220 µF × R) | 45 Hz at 16 Ω, 23 Hz at 32 Ω, < 0.1 Hz at 10 kΩ |
| JACK_DET, empty jack | 3.3 V × 48 / 1048 | 0.15 V, 3 µA |
| LED2, cell reversed | (V<sub>cell</sub> − 1.9 − 0.7 V) / 470 Ω | 2.3 mA at 3.7 V, 3.4 mA at 4.2 V; plus ≈ 10 mA through DW01A's R6 |

### Power budget

| State | Draw | Basis |
|---|---|---|
| Sleep (deepest POWMAN state, TX off) | ≈ 80 µA | RP2350 P1.7 ≈ 57 µA (datasheet table 1692, incl. flash), DW01A 3, LDO 1, divider 9, Q1's gate drive 4, TP4056 BAT 1, D4 leakage ≈ 4 (25 °C; ≈ 60 µA at 75 °C) |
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
    3.28 V (worst case at a 3.7 V cell). At a 3.5 V cell a worst-case LDO is
    in dropout anyway: 3.05 V, under VREG_AVDD's limit but above VREG_VIN's.
- **Slow VBUS decay (A2)**, 200 ms fall:

    | Cell | LDO | without D8 | with D8 |
    |---|---|---|---|
    | 3.5 V | typical | 2.80 V | 3.13 V |
    | 3.5 V | worst | 2.31 V | 2.73 V |
    | 3.7 V | typical | 3.01 V | 3.30 V |
    | 3.7 V | worst | 2.57 V | 2.97 V |

  Every case now stays above VREG_VIN's 2.7 V. A worst-case LDO still goes
  under VREG_AVDD's 3.135 V below a cell voltage of about 3.9 V; so
  firmware must tolerate a reset at that moment.
- **Reversed cell (A1)**, 3.7 V cell, `tools/sim/reversed.py`: with USB in and
  the charge FET on, 45 A peak and 37 mA steady before, 79 µA now; without
  USB 35 µA. A correct cell still charges at 367 mA, also from 2.4 V with
  the protector tripped (37 mA trickle from 1.5 V). Simplified FET models,
  Q6 threshold 0.65–1.45 V.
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
  - In the first draft at 75 °C, VIN (then Q3's gate) rises to 2.1 V:
    V<sub>GS</sub> −1.6 V, still on, but with less margin.
  - As built, VIN reaches ≤ 0.4 V and no longer drives Q3.

## ERC and DRC

- **ERC:** 0 errors, 0 warnings. The 250 warnings reported before were all
  "library not in the current configuration": the docker image had no
  global library tables. `tools/sch.sh` now installs the stock tables and
  runs ERC on the repo copy.
- **DRC with schematic parity:** 0 errors, 0 unconnected, 0 footprint
  errors. Footprints match their libraries. Left as accepted: about 35
  silkscreen notes (clipped at the board edge and at J2's shell pads,
  neighbouring part outlines 0.14 mm apart, two 0.8 mm labels) and one
  0.12 mm neck in the GND pour.
- **`tools/pcb/audit.py`** checks what DRC does not: no via in or against a
  pad, no corner sharper than 45°, no junction in the middle of a track
  (except in Raspberry Pi's regulator copper and D+'s jumper at J1), no
  loose track ends, no tracks under the USB-C shells.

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

0. **Before power:** check that L1's dot is on the silk dot, both side-view
   LEDs face the edge, and J1/J2 are seated. Leave U5 and the holder off if
   that is easier: the cell can be a bench supply on the holder's pads.
1. **J2, 5 V at 100 mA limit, no cell.**
   - TP2 ≈ 0 V (J2 doesn't feed VBUS).
   - TP3 ≈ 4.6 V, TP4 ≈ 4.3 V, TP6 3.30 V, TP7 1.10 V.
   - Draw under 30 mA (a blank RP2350 sits in USB boot).
2. **J1 to a PC:** it enumerates as RP2350 boot, since the flash is blank.
   Load firmware by UF2, before any cell is fitted (F12). Recovery is
   always: hold BOOT, tap RESET, release BOOT.
3. **Firmware smoke test:**
   - LED and button.
   - VBUS_DET follows J1, VBUS2_DET follows J2.
   - With no cell, STDBY_N is low and CHRG_N pulses (TP4056 datasheet).
4. **Cell from a bench supply at 3.7 V, 50 mA limit, USB unplugged.**
   - TP5 and TP4 ≈ 3.7 V, TP6 3.30 V. If TP5 and TP4 are dead, plug USB in
     briefly: the protector can need waking after a cell is first fitted.
   - Measure sleep current (target ~0.1 mA).
   - With the RP2350 pull-ups on CHRG_N/STDBY_N, measure TP3 (VIN): if it
     rises above ~0.5 V, TP4056 back-feeds through those pins (F6).
5. **Protection, before a real cell is charged** (bench supply as the cell; use
   one that can sink, or put a load resistor across it):
   - Raise to 4.40 V: the charge FET turns off (Q2 pin 4 goes low).
   - Lower to 2.35 V: the board is cut off (over-discharge).
   - Reverse the supply at 3.7 V, 20 mA limit: LED2 lights, and the draw is
     only R6's ~10 mA plus the LED's ~2 mA. **Repeat with USB connected:** the
     draw must not change and TP5 must stay at the charger's 4.2 V.
6. **Charging (real cell, USB meter on J1):**
   - About 370 mA plus the board's draw; CHRG_N low.
   - Stops at 4.2 V; STDBY_N low.
7. **Unplug test (H1, A2):** scope TP6 and TP4 on a part-charged cell. Pull
   the cable from J1, then J2; then leave the cable in and switch the charger
   off at the wall. TP6 should stay at 3.3 V.
8. **Analogue output:** with USB in and nothing plugged, JACK_DET is low; it goes
   high with a plug. Turn the DAC on: +3V3 (TP6) must not dip below 3.2 V.
   Listen on cheap headphones first, at low volume, then try a line input.
9. **Optical:** fit U5. Check the S/PDIF waveform on TP1 and play into the
   soundbar.
