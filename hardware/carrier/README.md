# Flipdot S3 Pico driver, rev A

A two-layer board that replaces the breadboard: it holds the Waveshare ESP32-S3-Pico in
sockets, the two ribbon headers, the 10k pull-downs, the 20 V / 5 V power stage, a
0.1 ohm resistor for measuring the coil current on a scope, and a hardware limit on the
strobe pulse length (a 74HC14, see "Strobe pulse limiter"). The
circuit is the bench wiring from `firmware/README.md` plus the module power plan in
`CLAUDE.md`, so the firmware does not change. Everything is through-hole and can be
soldered by hand. Board size 111 x 85 mm, four M3 holes.

Layout: ribbon B (COL-SEL4-7) on the left edge and ribbon A (COL-SEL0-3) on the right,
matching where each chain starts on the display: the top row's chain starts at its left
end, and the bottom row is rotated, so its chain starts at the right end. The S3 Pico sits
upright in the middle, USB towards the top edge, antenna at the bottom edge pointing away
from the panels. The COL-SEL pull-downs stand upright in a row above the S3 Pico's USB
end, the strobe limiter's pull-downs and diodes next to the left header, the limiter
itself (U3) in the bottom-left corner with its test points along the left edge, the
power stage below the shared lines on the right, with the 20 V screw terminal on the
bottom edge. The board name sits along the top edge, right of the 3V3 and GND test
points.

Status: designed and checked by KiCad (ERC and DRC clean, the board matches the
schematic), **not yet ordered or built**.

## Files

| File | What |
|------|------|
| `flipdot_carrier.kicad_pro` | open this in KiCad 10 |
| `flipdot_carrier.kicad_sch` | schematic |
| `flipdot_carrier.kicad_pcb` | board, placed and routed |
| `flipdot_carrier_schematic.pdf`, `flipdot_carrier_layout.pdf` | for viewing without KiCad |
| `flipdot_carrier_gerbers.zip` | the file a board maker needs |
| `flipdot.kicad_sym` | project symbols: the ESP32-S3-Pico, a single-unit 74HC14 and a +20V power symbol |
| `3d/` | approximate 3D models of the test point loops, one per colour (KiCad has none) |
| `tools/` | the generator that makes all of the above (see the end) |

## Parts

| Ref | Qty | Part | Notes |
|-----|-----|------|-------|
| U1 | 1 | Waveshare ESP32-S3-Pico | plugs in, not soldered |
| - | 2 | 1x20 female header, 2.54 mm | the S3 Pico's socket |
| - | 2 | 1x20 male pin header, 2.54 mm | soldered to the S3 Pico, if it has none |
| J1, J2 | 2 | 2x13 shrouded box header, 2.54 mm, straight | ribbon A (COL-SEL0-3), ribbon B (COL-SEL4-7) |
| J3 | 1 | 2-pole screw terminal, 5.08 mm pitch | 20 V in, from the PD trigger module |
| U2 | 1 | Recom R-78E5.0-1.0 | 5 V buck, SIP-3 |
| D1 | 1 | P6KE30CA, DO-15 (Reichelt P6KE 30CA) | bidirectional TVS, 25.6 V standoff, clamps ~41 V; fits either way round |
| D2, D3 | 2 | 1N5819, DO-41 | Schottky; replace the SS34 and SS14 of the module plan |
| C1 | 1 | 470 uF, 35 V or higher, radial, 12.5 mm max diameter, 5 mm lead spacing | coil rail bulk |
| C2 | 1 | 4.7 uF, 50 V, radial, 5 mm diameter, 2 mm lead spacing | buck input |
| C3 | 1 | 100 uF, 16 V, radial, Panasonic EEU-FR1C101: 5 mm diameter, 2 mm lead spacing, leads bent slightly to the 2.5 mm holes (footprint drawn for 6.3 mm diameter) | buck output (keep under 220 uF) |
| C4, C5 | 2 | 100 nF ceramic, 50 V X7R, 2.5 mm lead spacing (Reichelt 22853) | 3.3 V decoupling at each ribbon header |
| R1-R10 | 10 | 10k, 1/4 W | pull-downs: R1-R8 on COL-SEL0-7, R9 ROW-HIGH, R10 ROW-LOW (ribbon side of the limiter; R9/R10 on 7.62 mm lead spacing) |
| U3 | 1 | 74HC14, DIP-14 | strobe pulse limiter |
| - | 1 | DIP-14 socket, 7.62 mm | for U3, so it can be pulled for the bypass |
| R12, R13 | 2 | 10k, 1/4 W, 7.62 mm lead spacing | limiter node to GND, sets the cut-off with C6/C7 |
| R14, R15 | 2 | 220 ohm, 1/4 W, 7.62 mm lead spacing | limiter input |
| C6, C7 | 2 | 100 nF film (MKS2 or similar), 5 mm lead spacing, 7.2 x 2.5 mm body | limiter timing |
| C8 | 1 | 100 nF ceramic, 50 V X7R, 2.5 mm lead spacing (as C4, C5) | U3 decoupling |
| C9, C10 | 2 | 4.7 nF ceramic, C0G/NP0, 2.5 mm lead spacing | limiter node filter |
| D4, D5 | 2 | BAT85, DO-35 | limiter node clamp, band on the node |
| JP1, JP2 | 2 | none (two holes, 2.54 mm) | limiter bypass: a wire link, only with U3 pulled |
| R11 | 1 | 0.1 ohm, 10%, 2 W wirewound, Vitrohm BW235 (Reichelt 2W DRAHT 0,1), body 14.3 x 5.7 mm, 20.32 mm lead spacing; or Ohmite 12FR100E (Mouser), 1 %, body 10.6 x 2.4 mm, leads bent to fit | coil current sense; a wire link if not wanted |
| TP1-TP20 | 20 | Keystone miniature test point (not the compact 5005-5009 or 5121/5122, whose pins are too thick for the 1.0 mm holes): 4x 5117 blue, 6x 5116 green, 1x 5004 yellow, 2x 5003 orange, 3x 5001 black, 4x 5000 red | blue R-HI/R-LO/G-HI/G-LO, green ROW4/COL4/SEL0/SEL4/N-HI/N-LO, yellow 3V3, orange 5V/VSYS, black GND, red 20V/VIN/I+/I- |
| - | 1 | Joy-IT COM-ZY12PDN-ST (Reichelt DEBO USB-PD 1) | off the board, two wires to J3 |

## Before ordering

1. **S3 Pico row spacing.** Confirmed: the Waveshare board's pin rows measure 17.8 mm
   apart, matching the Raspberry Pi Pico footprint (17.78 mm), pin 1 next to USB.
2. **Antenna end.** Confirmed: the S3 Pico's antenna is on the short edge opposite USB,
   between the pins for GPIO39/40 and GPIO41/42. That end sits at the board's bottom
   edge (marked ANTENNA END). From the GPIO38 pin down to the board edge, across the
   S3 Pico's width plus a margin, there is no ground fill and no vias on either layer; the
   only copper is the four signal pins there and the tracks that reach them from the
   sides. The S3 Pico's GND pin 18 is left unconnected for the same reason.
3. **Ribbon pin 1.** The triangle on the silkscreen next to each header marks pin 1.
   Pin 1 is GND, pin 26 is 20 V. With the ribbons crimped as on the bench (pin 1 to
   pin 1), the red stripe goes on the triangle side.

## Test points

Labelled loops for a meter probe or a scope clip:

| Where | Test points |
|-------|-------------|
| top edge, left of the USB plug | R-HI, R-LO (the two strobes, ribbon side of the limiter), ROW4, COL4 (top address bits), SEL0, SEL4 (first panel on each ribbon) |
| top edge, right of the USB plug | 3V3, GND |
| power corner, bottom right | 20V, VIN, 5V, VSYS, GND, top to bottom in the order the power flows |
| right of R11, which stands upright above the power stage | I+ (bottom), I- (top): coil current |
| left edge, below ribbon B | G-HI, G-LO (limiter input, the GPIOs), N-HI, N-LO (limiter nodes, U3 pins 3 and 5), GND (the ground clip for limiter measurements) |

VIN is the buck's input, behind D2. If 5V reads 0 V with 20V present, VIN tells the
cases apart: about 0 V means D2 is in backwards or not connected; about 19.5 V means the
R-78E itself, or a short on the 5 V side. (A shorted C2 would pull 20V down as well.)

The strobes are the ones to watch on a scope: each pulse should be about 260 us, never
more than the firmware's 400 us ceiling. G-HI against R-HI (or G-LO against R-LO) shows
the limiter: the same pulse, about 1 us later on the ribbon side. A stuck strobe stays
high on G- but drops on R- after 0.5-0.9 ms, while N- shows the node decaying. Clip the
probe grounds on the GND loop in that column: on the breadboard a far ground lead turned
ground bounce into a misleading picture. A probe on N-HI/N-LO adds ~15 pF, nothing
next to the 4.7 nF there.

**Coil current.** The coils get their 20 V through R11 (0.1 ohm), which sits behind C1 so
it carries the pulses themselves. Probe I+ on one channel and I- on another, both ground
clips on GND, both channels AC-coupled at about 20 mV/div, and show CH1 - CH2: 100 mV is
1 A, so a 0.74 A pulse reads about 74 mV. Trigger on R-HI or R-LO with a third channel.
R11 takes about 0.6 % off the coil current (0.1 ohm against the coil's 16 ohm).

I+ is tapped straight off R11's pad. Ribbon B's current also leaves R11 straight from its
pad, but ribbon A's runs past the I- test point first, through about 5 mm of track, so
pulses on the bottom row (ribbon A) read about 3 % high.

R11 is only good to 10 %, so measure its real value once, before the S3 Pico goes in and
with no ribbons connected: set the bench supply to about 1 V with a 0.5 A current limit,
connect + to I- and - to I+ (at that voltage the current can only flow through R11),
read the current on the supply and the millivolts between I+ and I- on a multimeter, and
divide. Use that value instead of 0.1 ohm when converting scope readings to amps.

## Strobe pulse limiter (on rev A)

A hardware time limit on the two strobes, so a hung or buggy firmware cannot hold a
coil on (20 V across 16 ohm is 25 W). Each strobe goes GPIO - 220 ohm (R14/R15) -
100 nF film (C6/C7) - a node with 10k (R12/R13), a BAT85 (D4/D5, band on the node)
and 4.7 nF C0G (C9/C10) to GND - two 74HC14 Schmitt gates in series (U3, C8 100 nF
at pins 14/7, spare inputs 11 and 13 to GND) - the ribbon strobe pins, with R9/R10
and the R-HI/R-LO test points on the ribbon side. Normal pulses pass unchanged; a
stuck strobe is cut off after about 0.5-0.9 ms, so strobe pulses must stay under
~0.45 ms. Full design, timing and reasoning:
https://claude.ai/artifact/B7pmrbcj2HZDT4kigm89AG

On the board the gates differ from the breadboard so both node inputs sit next to the
GND pin: ROW-HIGH runs U3 pins 3 > 4 > 1 > 2, ROW-LOW pins 5 > 6 > 9 > 8. The 4.7 nF
node caps C9/C10 sit right at those pins, C10's ground running straight to pin 7 (see
the board rule below): they are what counts at the oscillation's ~15-30 MHz. The slow
node parts (R12/R13, D4/D5) and the ribbon-side pull-downs R9/R10 stand in a column
next to ribbon B, about 15-25 mm of track from U3 (not tested that way on the
breadboard). **Bypass:** if the limiter misbehaves, pull U3 from its socket and solder a
wire link into JP1 (ROW-HIGH) and JP2 (ROW-LOW), bottom edge, marked BYPASS (NO U3):
the GPIOs then drive the ribbons directly, as on the bench. Never fit the links with
U3 in its socket: its outputs would fight the GPIOs.

**Breadboard, 2026-12-05** (S3 Pico on USB, no panels, no 20 V):

| Test | ROW-HIGH | ROW-LOW |
|------|----------|---------|
| Normal pulses | 259.98 us, 68 captures | 259.97-259.98 us, 3.27 V, 63 captures |
| Stuck strobe cut off after | 0.50, 0.82-0.92 ms (4 runs) | 0.57, ~0.87 ms (2 runs) |
| Node after a falling edge | -0.42 to -0.46 V | not measured |
| Stuck strobe released | no stray pulse | not tested |

The idle strobe stays below 0.31 V meanwhile (probe crosstalk at the other channel's
edges). The cut-off falls inside the predicted 0.5-1.8 ms, the earliest run right at
the lower bound.

**Problem found 2026-12-05:** while the node ramps through the threshold, the output
can oscillate at full swing, about 30 MHz, before it settles low: 32 us once on
ROW-HIGH (clean on another run), 372 us on ROW-LOW, and over 3 ms with 100 uF added
across pins 14/7.

**Breadboard rebuild, 2026-12-23** (ROW-HIGH only; stuck input from a hand-plugged
3.3 V jumper, CH1 on the input, CH2 on pin 4):

- Real strobes: the input tapped off GPIO38 on the running 4 x 2 display, output to the
  scope only. The 260 us yellow-flip pulses pass unchanged: 260.0 us in and out, delay
  under one sample (0.16 us), 3.29 V in, 3.30 V out, no extra edges.
- Without node cap: cut-off at 0.92 ms, then the output hangs at ~1.5 V, oscillating at
  ~15 MHz between 0.9 and 2.1 V, still going 120 ms later. Jumper contact bounce can
  start it at once (18 us in one run).
- 4.7 nF from the node to the GND **rail**: no cure. Full-swing bursts after the
  cut-off of 2.7 ms once, over 4 ms twice.
- Cause, measured during the oscillation: the 74HC14's pin 7 bounces from -0.55 to
  +0.70 V against the GND rail at ~17 MHz (pin 14 likewise, 2.61-3.73 V), although
  the 100 nF sits in the same holes as pins 14 and 7. The whole chip moves on the
  inductance of its supply wires, while the node is tied to the rail, so each switch
  of the gate looks like a new input step. So it is ground bounce, coupled through the
  chip's own GND pin, not the output coupling into the node.
- Fix: a wire from pin 7's row to the 4.7 nF's ground point, so the node follows the
  chip's ground. Cut-off at 0.70 ms with a burst of 2.6 us (spikes of 6-70 ns), then
  clean 0 V to the end of the 4.5 ms window; a first run showed a few spikes over
  ~0.1 ms (read from a screenshot). A false start at 0.54 ms in the measured run came
  from the jumper: the input sagged to ~2.7 V and jumped back to 3.2 V just as the
  node reached the threshold.

The remaining burst is far too short to build coil current (L/R ~290 us). **Board
rule:** route the node caps' (C 4.7 nF, C0G) and node resistors' ground straight to
U3 pin 7 with C8 on pins 14/7, all on the ground plane, rather than through a long
ground path. Stuck strobe released (jumper moved from 3.3 V to GND, 3 captures): the
output stays below 0.2 V throughout, also while the input floats on the way.

**With the panels as load, 2026-12-23** (ROW-HIGH through the limiter into ribbon pin 10
of both ribbons, 4 x 2 display on PD power, limiter GND wired to the GND Wago; ROW-LOW
still direct): the whole display goes yellow and the staircase test is clean on all 8
panels. Pulses at pin 10 are 259.0-259.4 us for 260.0 us in, 3.29 V high, the rising
edge ~1 us late (220 ohm with the 4.7 nF, plus the ribbons); each edge rings across the
threshold 2-4 times within ~30 ns (overshoot to 3.59 / -0.59 V, ribbon reflections). A
stuck strobe (firmware idle, so no coil selected) is cut off at 0.68 ms with a single
clean edge and no burst. Not yet tested: ROW-LOW with the fix, and the 4.7 nF straight
from pin 1 to pin 7.

**Recommendation for rev A:** fit the limiter with the board rule above, U3 in a socket,
and a solder jumper per strobe from the GPIO straight to the ribbon, so the board still
works with U3 pulled if the limiter misbehaves. Strobe pulses must stay under ~0.45 ms
(earliest cut-off measured 0.50 ms).

## Ordering

Planned maker: **Aisler** (Germany), 2-layer standard boards. Aisler reads KiCad files
directly: upload `flipdot_carrier.kicad_pcb` (or `flipdot_carrier_gerbers.zip`) and check
its preview of both sides. The tightest rules used are 0.2 mm clearance, 0.3 mm tracks
and 0.3 mm via holes, within every maker's standard process. Parts from Reichelt.

Order only after the 20 V charger test (see CLAUDE.md, Power): if the charger does not
settle on 20 V with ~490 uF on the module's output, the board needs a coil-rail switch.
**Result: it depends on the charger.** One charger failed about half the time with
470 uF directly on the module's output, another passed every time (see CLAUDE.md).
**Decided:** no switched coil rail. A failed plug-in harms nothing and shows as a dark
LED on the PD module; replug, or use a charger that passed the test.

## Assembly

Solder the lowest parts first so the board lies flat on the bench:

1. R1-R10, R12-R15 (either way round). D4, D5 (BAT85): the band on the side the
   silkscreen marks.
2. D2, D3: the band is the cathode, the silkscreen marks it with a K. D1 (bidirectional)
   goes either way round.
3. C4-C10 (either way round), the DIP-14 socket for U3 (notch as on the silkscreen),
   R11 (either way round), and the 20 test point loops
   TP1-TP20 (either way round; colours as in the parts list and the 3D view).
4. The two 1x20 female headers for the S3 Pico. Plug the S3 Pico into them first so they line
   up, then solder.
5. J1, J2: the notch in the shroud goes on the side the silkscreen outline shows.
6. C1, C2, C3: the long leg is +, the stripe on the can is -, the silkscreen marks +.
7. U2: pin 1 (+Vin, marked on the module) in the leftmost hole, the body over its
   silkscreen outline.
8. J3: the wire openings face the bottom edge.

## First power-up

With the S3 Pico **out** of its socket and no ribbons connected:

1. Set the PD trigger to 20 V (LED dark blue) and connect it to J3: + on the left,
   - on the right, as marked.
2. Measure against a GND test point:
   - 20V test point, J1 pin 26 and J2 pin 26: about 20 V.
   - VIN test point: about 19.5 V (20 V minus D2).
   - 5V test point: about 5 V.
   - VSYS test point (also socket pin 39, right-hand row, second from the top):
     about 4.7 V (5 V minus the diode). **If this reads 20 V, stop.**
   - Every other socket pin: 0 V.
   - With U3 in its socket: R-HI and R-LO 0 V, U3 pin 14 about 0 V too (the 3.3 V
     comes from the S3 Pico, which is still out). JP1 and JP2 must be open.
3. Unplug, insert the S3 Pico (USB towards the top edge), power up again. The
   status LED should go blue, then yellow and green as on the bench. The 3V3 test
   point should now read about 3.3 V, R-HI and R-LO 0 V.
4. Unpower, then connect one ribbon between the board and a panel and check its
   orientation with a continuity meter, still unpowered: J3 - to the panel's ground
   plane (or its ribbon pin 1 or 2) must beep, J3 + to the panel's ground must not.
   A plug the wrong way round puts 20 V on the panel's ground pins. Repeat for the
   other ribbon, then power up.

## Regenerating

The schematic and board are generated by `tools/` and can be rebuilt with:

```sh
python tools/build.py
```

It needs KiCad 10 installed at its default path. It regenerates the schematic, runs ERC,
places and routes the board (about a minute and a half), runs DRC, and writes the
Gerbers and PDFs.

- `tools/design.py` holds the parts, their connections and their positions on the board.
- `tools/gen_sch.py` writes the schematic, `tools/gen_pcb.py` the board, using
  `tools/router.py`, a small autorouter.
- `tools/gen_3d.py` writes the test point models in `3d/`; `design.TP_COLOUR` picks the
  colour per test point.
- `tools/render.py out.png` draws the copper to a PNG for a quick look.

A rebuild overwrites the `.kicad_pcb`. To edit the board by hand in KiCad, do that from
then on and stop using `build.py` for the board; `python tools/build.py --no-pcb` still
rebuilds only the schematic.
