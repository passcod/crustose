# Router

Routes tracks on two outer layers, and on boards without planes draws the
power pours as well. No dependencies; same input, same output.

`router problem.txt routed.txt [passes] [clash price cap] [history step]`
exits with 1 if anything clashes or stays unconnected.

crustose uses it through `../prep.py` and `../finish.py`. For any other
two-layer board there are the scripts in `kicad/`:

| Script | Does |
|---|---|
| `strip.py board placed` | takes the tracks, vias and zones off a board |
| `export.py placed board.json problem.txt` | writes the router's problem file |
| `apply.py placed board.json problem.txt routed.txt out` | puts tracks, vias and pours on the board and fills them |
| `measure.py board board.json fill.txt` | bitmap of what KiCad filled; `router measure fill.txt` then gives the resistance of each path in `flows` |

Clearance, via size, hole and edge distances, track widths, the outline and
net ties come from the board. There is one clearance and one via size for the
whole board: the largest of its net classes.

## board.json

What the board file can't say. `boards/shunts/board.json` is an example.
Places are pads (`J1.2`) or names from `contacts`; units are mm, A and mOhm.

| Key | |
|---|---|
| `pours` | nets that get pours, with optional `sides` (`F`, `B`; both if left out). The others are joined by tracks |
| `style` | leave out for free-form borders. `straight`: rectangular zones, the same on both sides; the number is what a corner has to save, as a share of all power lost. `mirror`: the axis `x`, and pairs of nets to `swap` across it |
| `flows` | `from`, `to`, `amps`; optional `weight` (how much this path's loss counts) and `limit` (most mOhm, for `measure`) |
| `contacts` | bare copper on both sides, for clips: `net`, `rect`, and `clear`, a distance that other nets keep |
| `clear` | radius round a pad that other nets stay out of, for nuts, washers and lugs |
| `zone` | `clearance`, `min_width`, thermal `gap` and `spoke`, corner `radius` |
| `rules` | overrides any `RULE` in the problem file |

## How pours work

Each net starts with the copper nearest to its pads. The router then solves
for the current in every pour and moves each border towards the net that
loses less power per mm² there, until the total stops falling. Nets without
a flow are reference planes: they get what the others have little use for,
and copper opposite the tracks counts as useful to them. Tracks pay more to
cross copper that carries current. Stitching vias follow a 3 mm pattern
(sparser on planes), closer beside SMD pads that current changes layer at.

In the straight style the board is first cut into rectangles that keep the nets'
pads apart. Borders, or stretches of them, then slide while that saves more than
the corners it adds. A sense channel runs straight from a net tie to the nearest
zone without current.

A net tie's small pads are taps: only a track may reach them, and no pour goes
between the force pads.

## Tests

`./test.sh` needs docker and cargo, and takes about a minute. It runs the
unit tests, then routes each of `boards/*` twice and has KiCad check it: same
result, all connected, no DRC errors, every flow within its `limit`.

`boards/shunts` is [passcod/shunts](https://github.com/passcod/shunts) v2
without its copper. The limits are what the hand-made board measures.
