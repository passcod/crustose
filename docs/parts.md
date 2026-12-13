# Crustose — parts list (v1 draft)

Checked against the JLCPCB parts library on 2026-12-11. Stock and prices
change; re-check before ordering.

Library class: **Basic** (no loading fee), **Preferred** (extended, no loading
fee), **Ext** (extended, per-part-type loading fee at JLCPCB — about $3 each on
economic PCBA; verify at checkout).

## Core (JLCPCB PCBA)

| Ref | Function | Part | LCSC | Class | Stock | Unit $ | Package |
|---|---|---|---|---|---|---|---|
| U4 | MCU with 2 MB in-package flash | Raspberry Pi RP2354A | C41378174 | Ext | 898 | 1.25 | QFN-60 7×7 |
| Y1 | 12 MHz crystal (Pico 2 part) | Abracon ABM8-272-T3 | C20625731 | Ext | 12 051 | 0.40 | 3225-4 |
| L1 | RP2354 core regulator inductor, 3.3 µH (Pico 2 part, polarity-marked; dot on +1V1) | Abracon AOTA-B201610S3R3-101-T | C42411119 | Ext | 58 | 0.30 | 0806 |
| J1 | USB-C receptacle, 16-pin USB 2.0 | HRO TYPE-C-31-M-12 | C165948 | Ext | 199 352 | 0.19 | SMD |
| D2 | USB ESD (D+, D−, VBUS) | SRV05-4-P-T7 | C85364 | Preferred | 71 926 | 0.21 | SOT-23-6 |
| U1 | Li-ion charger, 4.2 V, set to 367 mA | TP4056-42-ESOP8 | C16581 | Preferred | 147 805 | 0.18 | ESOP-8 |
| U2 | Cell protector (PUOLOP; pinout checked: 1 OD, 2 VM, 3 OC, 4 TD n/c, 5 VCC, 6 GND) | DW01A | C351410 | Ext | 62 093 | 0.04 | SOT-23-6 |
| Q2 | Protector dual N-MOSFET (Hongjiacheng; pinout checked: 1 S1, 2/5 D, 3 S2, 4 G2, 6 G1, same as the FS8205A it replaced; 20 V, < 30 mΩ at 4 V) | HJ8205 | C20069150 | Preferred | 25 324 | 0.04 | SOT-23-6 |
| U3 | 3.3 V LDO, 1 µA Iq, 200 mA | Torex XC6206P332MR-G | C5446 | Basic | 734 728 | 0.13 | SOT-23 |
| Q1, Q3–Q5 | Reverse-polarity, load sharing, optical TX and RX power switches | AO3401A (P-ch) | C15127 | Basic | 802 514 | 0.08 | SOT-23 |
| D1, D3, D4, D6, D7 | VBUS OR (both USB-C), load-sharing, and Q3 gate drive from either VBUS | B5819W SL | C8598 | Basic | 1 715 884 | 0.02 | SOD-123 |
| D5 | Blocks reverse voltage on LED2 in normal use | 1N4148W | C81598 | Basic | 3 220 576 | 0.01 | SOD-123 |
| U6 | 2:1 S/PDIF source mux (optical in vs. generated; pinout checked, Nexperia Rev. 12) | 74LVC1G157GW | C135822 | Ext | — | 0.21 | SC-88 / TSSOP-6 |
| LED1, LED2 | Red low-battery LED; backwards-cell warning LED. Side view, at the board edge so they shine through a case wall | Lite-On LTST-S270KRKT | C125114 | Ext | 25 915 | 0.04 | 1.65×0.68 mm side view |
| SW1, SW2 | BOOTSEL, user button | TS-1187A-B-A-B | C318884 | Basic | 384 073 | 0.02 | 5.1×5.1 SMD |
| J2 | Second USB-C, power only (charger left plugged in) | HRO TYPE-C-31-M-17 | C283540 | Ext | 7 774 | 0.20 | SMD 6P |
| — | Resistors, capacitors | JLC Basic 0402/0603 | — | Basic | — | — | — |

Loading-fee (Ext) parts: U4, Y1, J1, J2, U2, U6, LED1/LED2 → 7 × ≈$3 (L1 is hand-fitted)
an order. Everything else is Basic or Preferred (no loading fee).

Basic/Preferred swaps checked on 2026-12-12, using JLC's library-type filter:

- Q2 FS8205A → HJ8205 (Preferred, same pinout): done.
- No Basic or Preferred USB-C receptacle, battery protector (DW01A family or
  single-chip XB5353/DW03 types), single-gate mux or side-view LED exists.
  Basic LEDs are top-view only (KT-0603R).
- Y1: the only Basic 12 MHz crystal is the Yangxing X322512MSB4SI (C9002):
  20 pF load and 80 Ω ESR, against the ABM8-272-T3's 10 pF and 50 Ω that
  the RP2350 design is specified with. That costs a lot of oscillator start-up
  margin, so it is not used.
- J2 could share J1's part (TYPE-C-31-M-12, 16-pin) to save one loading fee,
  at the cost of a new footprint and a reroute of that corner. J2 adds about US$0.20 a board plus one loading fee (≈$3 an order).
The cheaper TYPE-C-31-M-17A (C22464426, $0.11, 2 297 in stock) is an
alternative, but check its footprint against the -17's before swapping.

### Changes from the spec draft

- **RP2354A instead of RP2350A**: in stock, and its in-package flash removes
  the external flash chip.
- **TP4056 instead of MCP73831**: Preferred (no loading fee), status pins for
  the MCU, NTC input (tied off). Charge current set by RPROG = 3 kΩ → 367 mA.
  No 4.1 V option; 4.2 V it is.
- **XC6206 as the 3.3 V LDO**: Basic part, 1 µA quiescent current. 200 mA
  limit is enough (MCU + optical TX < 100 mA). Dropout means the rail sags
  below 3.3 V at low cell voltage; the firmware cutoff (≈ 3.45 V) keeps it
  above the RP2354's 3.135 V VREG_AVDD minimum (see [review.md](review.md)).
- **SRV05-4 instead of USBLC6-2SC6**: Preferred, covers VBUS too.

## Hand-soldered / sourced separately

| Ref | Function | Part | Source | Notes |
|---|---|---|---|---|
| L1 | RP2354 core regulator inductor, 3.3 µH, polarity-marked | Abracon AOTA-B201610S3R3-101-T | DigiKey / Mouser / element14 (buy spares) | JLC out of stock and its Global Sourcing route has proven unreliable, so hand-fitted (2026-12-13). 2.0×1.6 mm with bottom terminations: hot air or hotplate with paste. **Dot on pad 1 (+1V1, toward R11, silk dot).** Fit before first power-up. Left out of the JLC BOM and CPL |
| U5 | Optical transmitter | Multicomp Pro MP-FCR6842031T | element14 NZ 3712055 / 395890801, NZ$3.36 | **Locked in, ordered.** See below |
| BT1 | 18650 holder, 180° clip type (takes longer cells than spring holders) | MYOUNG BH-18650-B1BA002 | LCSC C2988620, US$1.47, 2 091 in stock | SMD, 77×21 mm. JLC PCBA can't assemble it (2026-12-12), so it is hand-soldered; the footprint's pads are 1.3 mm longer outward for the iron. Left out of the JLC BOM and CPL |
| J3 | Debug / UART header (optional) | 1×6 pin header, 2.54 mm | Any | Footprint only: SWCLK, SWDIO, RUN, UART_TX, UART_RX, GND |
| J4 | Coax RCA jack (optional) | Same Sky (CUI) RCJ-017, orange, right angle | LCSC C22359757, US$2.21, 45 in stock (any RCJ-01x colour fits) | Footprint `customs:RCA_SameSky_RCJ-01x_Horizontal` from the datasheet's recommended layout. Pads numbered to the KiCad symbol (1 centre, 2 shield); the datasheet numbers them the other way round. Any RCA jack with the same hole layout works |
| U7 | Optical receiver (optional) | Multicomp Pro MP-FCR6842032R | element14 3958909, about NZ$7.35 | Same family as U5. Pins 1 Vout, 2 GND, 3 Vcc (Cliff FCR6842032R datasheet v1.1), which matches the symbol. 2.7–5.5 V, 16 Mb/s. Footprint `customs:Toslink_RX_Multicomp_MP-FCR6842032R`: same pin and peg holes as U5, shorter body. The Cliff FCR684206R (optical receiver + RCA in one, NZ$16.54) was considered and rejected: it costs more than this part plus an RCA jack, stands 29 mm tall, and has a different footprint. JLC has no usable receiver (TORX1350 $27 with 1 in stock, PLR135 and FCR684205R out of stock); the Cliff FCR684205R is NZ$11.68 at element14 |

### Optical transmitter

**Chosen: Multicomp Pro MP-FCR6842031T** (element14 NZ, order code
3712055 / 395890801, NZ$3.36 ex GST). JLC has no usable stock of any TOSLINK
transmitter (TOTX1350: 2 units at $10.59; Everlight/generic: none), so this is
bought separately and hand-soldered.

From the datasheet (Multicomp Pro, 21/04/22 V1.0):

| | |
|---|---|
| Supply | 2.7–5.5 V; 3.3 V rail is fine (and stays above 2.7 V down to the 3.2 V battery cutoff) |
| Input | TTL: VIH ≥ 2.0 V, VIL ≤ 0.8 V — driven directly from an RP2354 GPIO |
| Speed | DC–16 Mb/s NRZ: 48 kHz and 96 kHz S/PDIF both fit |
| Current | 5 mA typ, 10 mA max (lower than the spec's power-budget estimate) |
| Pins | 1 GND, 2 Vcc, 3 Vin |
| Decoupling | 100 nF within 7 mm of the leads |

Footprint (datasheet "PCB layout", top view, 1.6 mm board):

- 3 pins, Ø0.8 mm holes, 2.54 mm pitch in a row.
- 2 plastic locating pegs, Ø2.6 mm (+0.1/−0) unplated holes, 7.62 mm apart,
  centred on the middle pin, 3.75 mm from the pin row towards the jack opening.
- Viewed from the front (looking into the jack), pins read 3-2-1 left to
  right. In `customs:Toslink_TX_Multicomp_MP-FCR6842031T` the opening faces
  −Y (up on screen) and pin 1 (square pad) is at −X (left); origin is pin 2.
- Body 9.5 mm wide, 13.5 mm deep; the dust plug sticks out ~7.3 mm in front.

MP-FCR6842032T (element14 3958910) has the same pinout and footprint, so it
is a drop-in alternative. The Cliff FCR684205T/208T are electrically the same
family but use a different peg layout (three Ø2.0 mm pegs) — not compatible
with this footprint.

**Check before ordering the PCB:** the part is on order. When it arrives,
print the footprint at 1:1 and press the real part onto it, since the pin-1
orientation is read from the drawings.

## Lifecycle and availability check (2026-12-11)

Everything except U5 (already ordered). JLC stock is from the JLC parts API on
this date; lifecycle status is from manufacturer pages where found, otherwise
distributor listings. Generic Chinese parts (TP4056, DW01A, FS8205A, B5819W,
1N4148W, TS-1187A, TYPE-C-31-M-12, Uniroyal/Samsung/Fenghua/Yageo
passives) have no published lifecycle data; their JLC stock (tens of
thousands to millions, mostly Basic) is the meaningful signal, and none is
at risk.

| Ref | Part | JLC stock | Status | Notes |
|---|---|---|---|---|
| U4 | RP2354A | 856 | Active | Raspberry Pi commits to production until at least January 2045 |
| **L1** | **AOTA-B201610S3R3-101-T** | **0** (2026-12-12; 58 the day before) | Active (distributors: Production) | **Out of stock at JLC (2026-12-12), and JLC PCBA flagged it.** **Decision 2026-12-12: keep the Abracon part** (the approved, polarity-marked one). Get it to JLC through Global Sourcing or a parts pre-order from DigiKey/Mouser, or fit it by hand. In-stock 3.3 µH 2016 parts checked that day, none with a documented polarity mark: TDK VLS201612HBX-3R3M-1 (C2042572, 3 847; dot pattern on top, not documented as polarity), cjiang FPB201610P-3R3MT1 (C29780723, 1 417; no marking), YJYCOIN YSMC201612H-3R3MB (C41405891, 1 687; YSMC-H series datasheet: molded, closed magnetic circuit, 3.3 µH ±20%, DCR 135/165 mΩ typ/max, saturation 2.7/2.3 A, heat rating 2.4/2.0 A, 2.0×1.6×1.2 mm, plain top with no polarity mark; recommended pads 0.8×1.7 mm with a 0.5 mm gap, and its 0.7 mm terminals also land on the Abracon footprint. The closest match on paper, but unmarked), cjiang FTC201610S3R3MBCA (C5832345, 78). Earlier note (2026-12-11): kept as-is despite low stock. It is the inductor the RP2350 regulator is specified and characterised with. If JLC can't supply it at order time, respin with a substitute: many 3.3 µH 2016 molded inductors are in stock (e.g. TDK VLS201612HBX-3R3M-1, C2042572, 3 847 in stock), but none is a verified drop-in, and polarity marking and orientation must be checked from the substitute's datasheet. JLC global sourcing from DigiKey/Mouser is another route. An Abracon EOL notice for the older ASPI-2010 series names AOTA-B201610S as its replacement, which points to AOTA being current |
| Y1 | ABM8-272-T3 | 11 877 | Active (DigiKey) | Regional stock varies elsewhere; fine at JLC |
| U6 | 74LVC1G157GW,125 | 8 332 | Active (Nexperia) | |
| U3 | XC6206P332MR-G | 734 914 (Basic) | Active (Arrow) | Torex's NRND notice is for the different XC6207 series |
| Q1, Q3–Q5 | AO3401A | 804 599 (Basic) | Mixed: AOS lists AO3401 in full production; a few distributors say NRND | Low risk: Basic, huge stock, many pin-compatible second sources at JLC |
| D1 | SRV05-4-P-T7 (ProTek) | 71 858 (Preferred) | No lifecycle data found | Healthy stock |
| J2 | HRO TYPE-C-31-M-17 | 7 774 | No lifecycle data (generic) | Healthy stock |
| BT1 | MYOUNG BH-18650-B1BA002 | 2 091 | No lifecycle data | Healthy stock; $1.28 at 10+ |
| LED1, LED2 | Lite-On LTST-S270KRKT | 25 915 (2026-12-12) | Not checked | Added 2026-12-12 as side-view LEDs; healthy stock |

Nothing in the design is obsolete or end-of-life. L1 is the one thin-stock
part; the plan is to order as-is and respin if JLC can't supply it.

## Firmware stack check

- `embassy-usb` 0.7.0 (2026-12-07) has a USB Audio Class 1.0 **speaker** class
  with explicit sample-rate feedback (`class::uac::device::speaker`), plus a
  UAC2 I/O box class. That covers the USB side.
- `embassy-rp` 0.10.0 supports RP235x (`rp235xa` feature; RP2354A is the A
  package).
