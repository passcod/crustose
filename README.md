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

- Optical receiver (U7, not fitted): suggested Multicomp Pro MP-FCR6842032R
  (element14 3958909; pins 1 Vout, 2 GND, 3 Vcc, matching the symbol). Its
  footprint is still to be drawn from its datasheet.
- RCA jack (J4, not fitted): footprint `customs:RCA_TBD` is a placeholder.
- Battery holder BT1 is the MYOUNG BH-18650-B1BA002 (SMT, assembled by JLC),
  footprint `customs:BatteryHolder_MYOUNG_BH-18650-B1BA002` drawn from its
  datasheet. Its locating peg's side is ambiguous in the drawing, so a hole is
  drilled on both sides of the axis.
- Place LED2 (backwards-cell warning) right next to the holder.
- The 12 MHz crystal circuit is tuned for 3.3 V IOVDD, and LDO dropout lowers
  the rail near battery cutoff. Consider a firmware cutoff around 3.4 V.
- Press the optical transmitter onto a 1:1 print of its footprint once it
  arrives.
