# Crustose

A battery-backed USB sound card with S/PDIF (optical) output that keeps
auto-standby soundbars and speakers awake by injecting a short, quiet tone
after a period of silence, even when the PC is off or unplugged.

- [Specification](docs/spec.md)
- [Parts list](docs/parts.md)

Hardware: KiCad 10, fabricated and assembled by JLCPCB.

## Schematic status

`crustose.kicad_sch` is the v1 draft (one sheet). It passes ERC with no
errors; the warnings left are library-table ones, because the check runs
outside a full KiCad install.

To check before layout:

- Optical receiver U7 (not fitted): Multicomp Pro MP-FCR6842032R, footprint
  drawn from the Cliff FCR6842032R datasheet; same pin and peg layout as the
  transmitter. RCA jack J4 (not fitted): Same Sky RCJ-017, footprint from its
  recommended layout. Test-fit both on a 1:1 print, like the transmitter.
- Battery holder BT1 is the MYOUNG BH-18650-B1BA002 (SMT, assembled by JLC),
  footprint `customs:BatteryHolder_MYOUNG_BH-18650-B1BA002` drawn from its
  datasheet. The peg is at the + end; which side of the long axis it sits
  on is ambiguous in the drawing, so a hole is drilled on both sides.
- Place LED2 (backwards-cell warning) right next to the holder.
- The 12 MHz crystal circuit is tuned for 3.3 V IOVDD, and LDO dropout lowers
  the rail near battery cutoff. Consider a firmware cutoff around 3.4 V.
- Press the optical transmitter onto a 1:1 print of its footprint once it
  arrives.
