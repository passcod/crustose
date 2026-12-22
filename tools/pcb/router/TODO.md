# Router: what's missing

The router does what crustose needs and no more. This is the list to work from
when another board needs it, at which point it moves to its own repository.
Build an item when a board calls for it, not before.

"Exporter" is `../prep.py`, which writes the problem file; "importer" is
`../names.py` and `../finish.py`, which put the routes on the board.

## First, to run on any other board

- [ ] **Rules from the board, not constants.** Clearance, via size and drill,
      hole spacing, edge distances and via-to-pad distance are constants at the
      top of `src/main.rs`. Read them from the problem file, filled in from
      KiCad's design rules.
- [ ] **Track widths and clearances per net class.** Clearance is one number
      for every net. Widths are limited to three (0.2, 0.25, 0.3 mm: `HW`), and
      which net gets which is a list in the exporter.
- [ ] **Exporter free of crustose.** Hardcoded in it: board outline and size,
      plane and power net names, USB net names, connector keepouts, references
      U4 and U6, mounting holes found by an `H` prefix, and `LINKS` from
      `place.py`. Take these from the board (Edge.Cuts, zones, net classes,
      rule areas) or a small config file.
- [ ] **Non-rectangular outlines and cut-outs.** The board is a plain rectangle.
- [ ] **SMD parts on the back.** The exporter skips back-only pads silently,
      so today they'd be neither connected nor avoided.
- [ ] **Importer for any board**: routes into a `.kicad_pcb`, separate from
      this project's silk, pours and stitching.
- [ ] **Test boards** with known answers, run in CI: routes fully, passes DRC
      and `../audit.py`, same output twice. `audit.py` also has power net names
      and connector positions to take out.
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
- [ ] **Two-layer boards.** No planes: GND and power have to be routed or
      poured, and a via alone no longer connects a pad.
- [ ] **Several via sizes**, and blind, buried or in-pad vias where the fab
      offers them.
- [ ] **Finer or no grid.** Everything snaps to 0.1 mm. Pads off the grid and
      pitches under 0.4 mm are the likely trouble.
- [ ] **Necking down.** A wide track can't narrow to reach a fine-pitch pad, so
      one width has to suit the whole net.
- [ ] **T junctions, optionally.** Nets join only at pads, vias or their own
      pour. Good for looks, but it costs space on dense boards.
- [ ] **Pours made by the router.** Power areas are hand-drawn polygons, and
      other nets can't cross them.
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
