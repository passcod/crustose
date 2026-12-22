# Router: what's missing

The router does what crustose and `boards/shunts` need and no more. This is
the list to work from when another board needs it, at which point it moves to
its own repository.
Build an item when a board calls for it, not before.

"Exporter" is `kicad/export.py`, which writes the problem file; "importer" is
`kicad/apply.py`, which puts the routes on the board. crustose still has its
own (`../prep.py`, `../finish.py`), with its planes, USB and stitching.

## First, to run on any other board

- [ ] **Clearances and vias per net class.** The exporter takes the largest of
      each for the whole board. Track widths are per class.
- [ ] **Move crustose to the generic exporter**, which needs inner planes in it
      (fan-outs, and GND vias beside signal vias).
- [ ] **SMD parts on the back**: the generic exporter passes them on, but no
      test board has any. `../prep.py` skips back-only pads silently.
- [ ] **More than one outline** (panels). Cut-outs are only tested in the
      router (`tests/cases.rs`), not through the exporter.
- [ ] **CI.** `test.sh` runs by hand. crustose itself isn't in it: check that
      `../../pcb.sh route` leaves `../routes.txt` as it was.
- [ ] **A licence.**

## Routing features

- [ ] **Differential pairs.** Route both lines together at a set width and gap,
      with paired vias (and GND vias beside them), a limit on uncoupled length,
      and a way to split around ESD parts and series resistors. Needed for USB
      high speed, Ethernet, HDMI and the like. crustose's USB is full speed
      only, so it is drawn by hand in `place.py` and isn't coupled.
- [ ] **Length matching**, within a pair and across a group, with meanders.
      Only useful after pairs, or for parallel memory.
- [ ] **Impedance.** Work out width and gap from the stackup and a target.
- [ ] **Inner signal layers.** Two layers (F, B) are built in; the inner ones
      are assumed to be planes. Includes choosing which layers count as a return
      path for the GND via rule.
- [ ] **Several via sizes**, and blind, buried or in-pad vias where the fab
      offers them.
- [ ] **Via rings only on connected layers**, on by default, with an opt-out in
      `board.json`: keep the top and bottom rings (KiCad's "start, end, and
      connected layers"), or keep them all. Where a ring is gone, use
      hole-to-copper clearance instead of via-to-copper, so tracks and pours
      get the space. The importer sets the same mode on the vias.
- [ ] **Finer or no grid.** Everything snaps to 0.1 mm. Pads off the grid and
      pitches under 0.4 mm are the likely trouble.
- [ ] **Necking down.** A wide track can't narrow to reach a fine-pitch pad, so
      one width has to suit the whole net.
- [ ] **T junctions, optionally.** Nets join only at pads, vias or their own
      pour. Good for looks, but it costs space on dense boards.
- [ ] **Pours on inner layers**, and beside hand-drawn ones. crustose's power
      areas are still polygons in `place.py`, which other nets can't cross.
- [ ] **Heat.** Pours are shaped by power lost, at 20 C and in 1 oz copper.
      Nothing checks how warm the narrowest place gets.
- [ ] **Thermal reliefs in the current solver.** It takes pads as joined all
      round, so it doesn't see a spoke that a border cuts off. `measure` does.
- [ ] **BGA escape routing.**

## Quality and speed

- [ ] **Try several settings by itself.** The result depends on the price cap
      and history step (`ROUTER` in `../../pcb.sh`); on crustose the four tried
      gave totals from 2306 to 2503. Run a few in parallel and keep the best.
- [ ] **Order of nets.** They are routed in file order (by name).
- [ ] **Polish more than one net at a time.** It lifts one net and keeps the
      change if it is cheaper, so two nets that would both gain by swapping
      never do.
- [ ] **Partial re-route.** Moving one part means routing everything again.
      Keep the old routes that still fit as the starting point.
- [ ] **Neck at the pad.** DRC finds one 0.13 mm neck where a track meets
      U4 pin 53 at an angle. Check the width of the join, not only clearance.
- [ ] **Better report when stuck**: a picture of the clashes, not only the net
      names and `WHY=1`'s coordinates.
