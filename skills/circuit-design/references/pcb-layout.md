# PCB layout

## Track width vs current (IPC-2221, outer layer, 1oz copper, about 10C temperature rise)
| Current | Min width | Comfortable |
|---|---|---|
| < 0.3A (signals) | 0.15mm | 0.2-0.25mm |
| 0.5A | 0.15mm | 0.3mm |
| 1A | 0.3mm | 0.5mm |
| 2A | 0.8mm | 1.0mm |
| 3A | 1.4mm | 1.5-2mm |
| 5A | 2.8mm | 3mm+ or a pour |
- Inner layers carry about half the current for the same width (use ~2.5x wider).
- 2oz copper roughly halves the width needed. Use pours (zones) for high-current paths.
- A standard 0.3mm via carries roughly 1A; use several vias for power.
- Cheap fab minimums (JLCPCB-class 2-layer): 0.127mm track/space (use 0.15-0.2mm), 0.3mm via drill. The kicad-check
  skill has the exact limits.

## Ground
- Two-layer board: make the bottom layer an (almost) unbroken ground pour; route signals on top; short jumps on the
  bottom only. Four-layer: layer 2 solid ground (best single improvement for noise and EMC).
- Every signal's return current flows in the ground directly under it. A slot or split under a trace forces a detour
  = noise and radiation. Don't route across splits.
- Stitch top and bottom ground pours with vias every ~5-10mm, and around the board edge for RF boards.

## Placement (do this before routing; it decides most of the result)
1. Connectors, buttons, LEDs, mounting holes: fixed by the enclosure.
2. Power entry and regulators near the power connector; hot parts away from sensors and electrolytic caps.
3. Main chips; then their decoupling caps right at the power pins (the cap is between the pin and the via to ground).
4. Crystals within a few mm of the MCU; switching regulator parts exactly as the datasheet layout shows.
5. Group by function (power, digital, analog, RF) so their currents don't mix.
- Leave space around fine-pitch parts for rework, and 0.5mm+ from parts to the board edge (more for V-score panels).

## Routing order
Power and critical signals first (crystals, USB, switching regulator loops, analog), then the rest.
- Short and direct; 45-degree corners (right angles are fine electrically but 45 is the convention).
- Differential pairs together, length-matched, no vias if you can avoid them.
- Keep fast and switching traces away from the board edge and from analog inputs.

## Switching regulators and motors
- The hot loop (input cap -> switch -> diode/FET -> back) must be as small as possible on one layer.
- Keep the SW node copper small; keep feedback traces away from it and the inductor.
- Motor and LED-strip currents: wide traces directly from the connector, not through the logic ground area.

## Heat
- Exposed pads (QFN, DPAK, SOT-223 tab) need copper area and thermal vias (0.3mm, ~1mm pitch) to inner/bottom planes.
- Rough theta_JA improves a lot with copper: SOT-223 ~ 100 C/W with minimum pad, ~ 50-60 C/W with ~ 1-2 square cm.
- Keep electrolytic capacitors away from hot parts (life halves for every 10C hotter).

## Mechanical and manufacturing
- Board outline closed on Edge.Cuts; mounting holes with keep-out around screw heads (~5.5mm for M3).
- Silkscreen: pin 1 marks, polarity of diodes/LEDs/electrolytics, connector labels, board name and revision.
- Test points on power rails, ground and key signals; a ground point for the scope clip.
- Fiducials and panelization only matter for machine assembly; follow the assembler's rules.

## Mains and high voltage
- Clearance (through air) and creepage (along the surface) grow with voltage and safety class: several mm for 230V
  mains, more for reinforced isolation. Add slots (milled cutouts) under isolation gaps (e.g. optocouplers).
- No copper pours near the high-voltage side; wide, short traces; fuses at the input.
- Recommend a certified module and an experienced reviewer for anything on mains.

## EMC basics (passing emissions tests, avoiding interference)
- Solid ground plane, short return paths, small loops.
- Slow down edges you don't need fast (series resistor), filter cables where they leave the board (ferrite + cap).
- Clock and switching parts away from connectors; cables act as antennas.
