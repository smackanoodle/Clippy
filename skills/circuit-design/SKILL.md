---
name: circuit-design
description: START HERE for any electronics task - designing, building, drawing or reviewing a circuit, schematic or PCB (KiCad), choosing parts or values (LED resistor, pull-up, regulator...), or asking how a circuit works. Safety-checks the circuit first, explains electronics from basics to advanced, and says which kicad-* skill to load next.
---

# Circuit design (start here)

## 1. Safety check FIRST, before building or changing anything
Look at the circuit the user asked for. If anything would destroy a part, start a fire, or hurt someone, say so,
propose the fix, and wait for their answer before you build. Do this even if they did not ask for a review.
- LED or diode straight across a supply: it burns out. Add a series resistor R = (Vsupply - Vf) / I.
  5V red LED at 10mA: (5 - 2.0) / 0.010 = 300 ohm, use 330 ohm.
- A short: supply to ground through only wire, a switch, a fuse or a closed contact.
- A voltage or current above a part's rating (3.3V chip on 5V; microcontroller pin driving a motor or relay).
- Transistor base/gate without a resistor; relay, motor or solenoid without a flyback diode.
- Li-ion cells without a protection circuit and proper charger; anything on mains (110/230V AC): recommend a
  certified power module and an experienced person checking it.
Then state the values you chose and why (one line each).

## 2. Know the electronics: read the reference that fits BEFORE designing
Use the read tool on these files in this skill's `references/` folder (each one is short):
- `basics.md`: Ohm's law, power, dividers, LED resistors, resistor/capacitor ratings, pull-ups, buttons, E-series values
- `building-blocks.md`: transistor and MOSFET switches, relays and motors, op-amps, RC filters, crystals, level shifting
- `power.md`: regulators (heat!), buck/boost, decoupling, batteries, USB power, reverse-polarity and fuses
- `interfaces.md`: logic levels, MCU pin limits, I2C/SPI/UART/USB, ADC inputs, ESD protection on connectors
- `pcb-layout.md`: track width vs current, ground planes, placement, high-speed signals, heat, mains clearances
- `nfc-rf.md`: NFC tags and coil antennas (tuning, keep-outs, testing with a phone), RF modules and antennas
Use numbers from the part's datasheet when the user has one; the references give typical values.

## 3. Fast path for a new board: start from a tested example script
Each script in `examples/` builds a whole board: schematic, board, placement, tracks, pours, ERC and DRC.
- `led_board.py`: 1x1 inch, 5V header -> 330 ohm -> LED. The simplest pattern.
- `nfc_tag.py`: NFC tag a phone writes to (ST25DV04KC, JLC parts, coil and tuning cap sized for the board).  For
  ANY NFC tag request call the `nfc_tag_board` tool (folder, size like `3.5x2in`). Never write your own script for it.
For other boards: pick the closest example, then
1. `mkdir -p ~/kicad/NAME` and copy the example there as `build.py`; read it.
2. Edit only what differs: parts (`s.add`), wiring (`s.power`, `s.connect`), board size, `b.place`, `b.connect`.
3. `python3 build.py ~/kicad/NAME`. It must end with `RESULT: DRC errors 0, unconnected 0, schematic mismatches 0`
   and ERC 0. If not, fix build.py, delete the folder's KiCad files, and run it again.
Choose parts with `jlc_parts` first (Basic parts have no setup fee) and paste its `s.add(...)` line.
Only load the kicad-* skills below when the board needs more than this.

## 4. Bigger work: load the matching skill
| Task | Load |
|---|---|
| New project or board | `kicad-new-project`, then `kicad-schematic` |
| Draw or change a schematic | `kicad-schematic` (never hand-write .kicad_sch files) |
| Choose real, orderable parts | `kicad-part-selection` |
| Review the circuit | `kicad-schematic-review` |
| Place parts / route tracks / edit board | `kicad-placement` / `kicad-routing` / `kicad-board-edit` |
| ERC, DRC and fab limits before ordering | `kicad-check` |
| Simulate a stage | `kicad-simulate` |
| Gerbers, STEP / assembly files | `kicad-fab-export` / `kicad-assembly-export` |
| Pin lists, nets, pictures | `kicad-view` |
| How to test the built board | `kicad-bringup` |
| Make a symbol or footprint | `kicad-library` |

On this computer (Fedora, KiCad 10), the placeholders in those skills are:
- `$KPY` and `$K` are already set in bash (python3 with pcbnew; kicad-cli).
- `<scratch>` = `/tmp/clippy-kicad` (run `mkdir -p /tmp/clippy-kicad` first).
- `<skill dir>` = the folder shown when you load that skill. Stock libraries: `/usr/share/kicad/symbols`, `/usr/share/kicad/footprints`.
- You cannot see pictures. When a skill makes a PNG or PDF, give the user the path (`xdg-open PATH`) and use
  text output (pin lists, nets, ERC/DRC) for your own checks.

## 5. Tools this skill added
- `nfc_tag_board`: builds a whole NFC tag board (chip, coil, cap, JLC parts, routing, ERC/DRC) in one call.
- `jlc_parts`: JLC parts with LCSC numbers, stock, price, Basic/Extended, and a ready `s.add(...)` line.
- `nfc_coil`: designs an NFC coil antenna for a tag chip and writes its footprint (read `nfc-rf.md` first).
- `kicad_overview`: parts list, board size, and likely mistakes. `kicad_check`: ERC + DRC summary.
- `kicad_nets`: what a part (`part: "U1"`) or a net (`net: "VCC"`) connects to. Check a suspicion here before claiming it.
- Before ordering: `python3 <kicad-check dir>/check.py board.kicad_pcb` (JLC limits) and `kicad-assembly-export`.

## Rules
- `sch.py` has no command line (running it only prints its help): write a build.py that imports it, like the examples.
- If a command fails twice the same way, stop repeating it: read the error and the skill, then change the approach.
- Don't edit .kicad_sch/.kicad_pcb text by hand; use the kicad-* scripts, or tell the user what to change in KiCad.
- If KiCad has the file open (a `~NAME.kicad_sch.lck` file exists), ask the user to close it first.
- Explain at the user's level: short, concrete, with the formula and the numbers you put in.
