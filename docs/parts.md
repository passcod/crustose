# Crustose — parts list (v1 draft)

Checked against the JLCPCB parts library on 2026-12-11. Stock and prices
change; re-check before ordering.

Library class: **Basic** (no loading fee), **Preferred** (extended, no loading
fee), **Ext** (extended, per-part-type loading fee at JLCPCB — about $3 each on
economic PCBA; verify at checkout).

## Core (JLCPCB PCBA)

| Ref | Function | Part | LCSC | Class | Stock | Unit $ | Package |
|---|---|---|---|---|---|---|---|
| U1 | MCU with 2 MB in-package flash | Raspberry Pi RP2354A | C41378174 | Ext | 898 | 1.25 | QFN-60 7×7 |
| Y1 | 12 MHz crystal (Pico 2 part) | Abracon ABM8-272-T3 | C20625731 | Ext | 12 051 | 0.40 | 3225-4 |
| L1 | RP2354 core regulator inductor, 3.3 µH (Pico 2 part, polarity-marked) | Abracon AOTA-B201610S3R3-101-T | C42411119 | Ext | 136 | 0.30 | 0806 |
| J1 | USB-C receptacle, 16-pin USB 2.0 | HRO TYPE-C-31-M-12 | C165948 | Ext | 199 352 | 0.19 | SMD |
| D1 | USB ESD (D+, D−, VBUS) | SRV05-4-P-T7 | C85364 | Preferred | 71 926 | 0.21 | SOT-23-6 |
| U2 | Li-ion charger, 4.2 V, set to ≈400 mA | TP4056-42-ESOP8 | C16581 | Preferred | 147 805 | 0.18 | ESOP-8 |
| U3 | Cell protector | DW01A | C351410 | Ext | 62 093 | 0.04 | SOT-23-6 |
| Q1 | Protector dual N-MOSFET | FS8205A | C2830320 | Ext | 129 333 | 0.05 | SOT-23-6 |
| U4 | 3.3 V LDO, 1 µA Iq, 200 mA | Torex XC6206P332MR-G | C5446 | Basic | 734 728 | 0.13 | SOT-23 |
| Q2–Q4 | Load sharing, reverse-polarity, optical TX power switch | AO3401A (P-ch) | C15127 | Basic | 802 514 | 0.08 | SOT-23 |
| Q5 | Spare N-ch (battery-sense switch if needed) | AO3400A | C20917 | Basic | 1 393 622 | 0.08 | SOT-23 |
| D2, D3 | Load-sharing / VBUS OR Schottky | B5819W SL | C8598 | Basic | 1 715 884 | 0.02 | SOD-123 |
| LED1 | Red status LED | KT-0603R | C2286 | Basic | 9.7 M | 0.01 | 0603 |
| SW1, SW2 | User button, BOOTSEL | TS-1187A-B-A-B | C318884 | Basic | 384 073 | 0.02 | 5.1×5.1 SMD |
| — | Resistors, capacitors | JLC Basic 0402/0603 | — | Basic | — | — | — |

Loading-fee parts in the core: U1, Y1, L1, J1, U3, Q1 → 6 × ≈$3.

### Changes from the spec draft

- **RP2354A instead of RP2350A**: in stock, and its in-package flash removes
  the external flash chip.
- **TP4056 instead of MCP73831**: Preferred (no loading fee), status pins for
  the MCU, NTC input (tied off). Charge current set by RPROG ≈ 3 kΩ → ≈400 mA.
  No 4.1 V option; 4.2 V it is.
- **XC6206 as the 3.3 V LDO**: Basic part, 1 µA quiescent current. 200 mA
  limit is enough (MCU + optical TX < 100 mA). Dropout means the rail sags
  slightly below 3.3 V near the 3.2 V firmware cutoff; fine for the RP2354 and
  the optical TX (check its minimum supply).
- **SRV05-4 instead of USBLC6-2SC6**: Preferred, covers VBUS too.

## Hand-soldered / sourced separately

| Ref | Function | Part | Source | Notes |
|---|---|---|---|---|
| U5 | Optical transmitter | Toshiba TOTX1350(F) (reference) | **Problem — see below** | 3-pin, 2.54 mm, through-hole |
| BT1 | 18650 holder | BH-18650-1 | LCSC C49118395, $0.27, 689 in stock (Ext) | Through-hole; or clips MY-18650-02 (C2979182) |
| J2 | Coax RCA jack (optional) | Generic PCB RCA | Local / AliExpress | Not at JLC by search |
| U6 | Optical receiver (optional) | Toshiba TORX1350 (reference) | Same problem as U5 | |
| U7 | 2:1 mux (optional, for optical in) | 74LVC1G157GW | LCSC C135822, $0.21 (Ext) | TSSOP-6, 0.65 mm — hand-solderable. Bypassed by a 0 Ω jumper when not fitted, saving a loading fee. |

### Optical transmitter sourcing

JLC barely stocks consumer TOSLINK modules:

- TOTX1350(F) C17385653: **2 in stock at $10.59**.
- Everlight PLT133/T10W, DLT1150-type generics: listed, **0 stock**.

Options:

1. JLC Global Sourcing (DigiKey/Mouser stock) for TOTX1350 — not checkable
   from the API used here.
2. Buy locally or online (generic DLT1150/JX-T1-type modules are cheap on
   AliExpress, but slow) and hand-solder.
3. Buy the 2 JLC has, for the first 2 boards.

Pinouts differ between brands, so the footprint must follow the exact part
chosen. Decide the source before drawing the footprint.

## Firmware stack check

- `embassy-usb` 0.7.0 (2026-12-07) has a USB Audio Class 1.0 **speaker** class
  with explicit sample-rate feedback (`class::uac::device::speaker`), plus a
  UAC2 I/O box class. That covers the USB side.
- `embassy-rp` 0.10.0 supports RP235x (`rp235xa` feature; RP2354A is the A
  package).
