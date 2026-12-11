# Crustose

A battery-backed USB sound card with S/PDIF (optical) output that keeps
auto-standby soundbars and speakers awake by injecting a short, quiet tone
after a period of silence, even when the PC is off or unplugged.

- [Specification](docs/spec.md)
- [Parts list](docs/parts.md)

Hardware: KiCad 10, fabricated and assembled by JLCPCB.

## Schematic status

`crustose.kicad_sch` is the v1 draft (one sheet). It passes ERC with no
errors; the warnings left are the placeholder RCA footprint and, outside a
full KiCad install, the stock libraries.

To check before layout:

- **FS8205A (Q2) and 74LVC1G157 (U6) pin numbers are provisional.** U6 is
  now always fitted, so this matters for v1. They
  need checking against the LCSC datasheets (C2830320, C135822).
- Optical receiver (U7, not fitted): part and pinout not chosen yet.
- RCA jack (J4, not fitted): footprint `customs:RCA_TBD` is a placeholder.
- Battery holder footprint is the stock Keystone 1042; confirm it matches
  the holder actually used.
- The 12 MHz crystal circuit is tuned for 3.3 V IOVDD, and LDO dropout lowers
  the rail near battery cutoff. Consider a firmware cutoff around 3.4 V.
- Press the optical transmitter onto a 1:1 print of its footprint once it
  arrives.
