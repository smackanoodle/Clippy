#!/usr/bin/env python3
"""Worked example: a complete 1 x 1 inch (25.4 mm) board, 5V in on a 2-pin header -> 330 ohm -> red LED -> GND.
Draws the schematic, makes the board, places, routes, pours ground and runs ERC + DRC. Tested with KiCad 10.

Copy it, change the PARTS / wiring / placement sections, and run:  python3 build.py ~/kicad/my_board
It needs the kicad-schematic and kicad-board-edit skills (roccoagain/kicad-agent-skills) installed."""
import os
import sys
from pathlib import Path

NAME = "led_board"
SIZE = 25.4  # board width = height in mm (1 inch)

# find the kicad-* skills' scripts
for root in ("~/.agents/skills", "~/.config/clippy/skills", "~/.claude/skills"):
    root = Path(root).expanduser()
    if (root / "kicad-schematic/sch.py").exists():
        sys.path[:0] = [str(root / "kicad-schematic"), str(root / "kicad-board-edit")]
        break
else:
    sys.exit("kicad-schematic / kicad-board-edit skills not found in ~/.agents/skills")
from sch import Schematic  # noqa: E402
import board  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else ".").expanduser()
out.mkdir(parents=True, exist_ok=True)
os.chdir(out)
if Path(f"{NAME}.kicad_sch").exists():
    sys.exit(f"{out}/{NAME}.kicad_sch already exists; pick another folder or delete it first")

# ---- 1. schematic (coordinates in mm, on the 1.27 mm grid; y points down)
s = Schematic.new(f"{NAME}.kicad_sch", title="5V LED board", date="2026-11-16")
s.add("Connector_Generic:Conn_01x02", "J1", (50.8, 63.5), value="5V IN", mirror="y",
      footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
s.add("Device:R", "R1", (76.2, 58.42), value="330", footprint="Resistor_SMD:R_0805_2012Metric")
s.add("Device:LED", "D1", (76.2, 71.12), value="Red", footprint="LED_SMD:LED_0805_2012Metric", rot=90)
# input connector: pin 1 = +5V, pin 2 = GND, each with a PWR_FLAG (tells ERC the power comes from here)
x1, y1, *_ = s.pin("J1", "1")
x2, y2, *_ = s.pin("J1", "2")
s.wire(("J1", "1"), (x1 + 7.62, y1), (x1 + 7.62, 50.8)); s.power_at(x1 + 7.62, 50.8, "+5V")
s.wire((x1 + 7.62, 53.34), (x1 + 15.24, 53.34)); s.power_at(x1 + 15.24, 53.34, "PWR_FLAG")
s.wire(("J1", "2"), (x2 + 7.62, y2), (x2 + 7.62, 78.74)); s.power_at(x2 + 7.62, 78.74, "GND")
s.wire((x2 + 7.62, 76.2), (x2 + 15.24, 76.2)); s.power_at(x2 + 15.24, 76.2, "PWR_FLAG", (0, 1))
# the circuit: +5V -> R1 -> LED anode (pin 2); LED cathode (pin 1, K) -> GND
s.power("R1", "1", "+5V")
s.connect(("R1", "2"), ("D1", "2"))
s.power("D1", "1", "GND")
s.save()  # prints lint and ERC; both should show 0

# ---- 2. board: outline, rules, parts from the schematic
board.new_board(f"{NAME}.kicad_pcb", SIZE, SIZE)  # outline from (100,100) to (100+SIZE, 100+SIZE)
board.set_rules(f"{NAME}.kicad_pro", classes={"Power": {"nets": ["+5V", "GND"], "track_width": 0.5}})
board.sync(f"{NAME}.kicad_pcb")

# ---- 3. place, route, pour, check
b = board.Board(f"{NAME}.kicad_pcb")
b.place("J1", 105, 112.7)             # x, y of the part's origin in mm; rot= turns it
b.place("R1", 114, 108, rot=270)
b.place("D1", 114, 117.5, rot=90)
b.connect(("J1", "1"), ("R1", "1"))   # tracks pad to pad (net and width come from the pads / net class)
b.connect(("R1", "2"), ("D1", "2"))
b.connect(("D1", "1"), ("J1", "2"))
b.zone("GND", ["F.Cu", "B.Cu"], pads="solid")  # ground pour on both sides
b.text("5V LED", 117.5, 122.5)
rep = b.save()                        # refills zones and runs DRC
errors = [v for v in rep["violations"] if v["severity"] == "error"]
print(f"RESULT: DRC errors {len(errors)}, unconnected {len(rep['unconnected_items'])}, "
      f"schematic mismatches {len(rep['schematic_parity'])}")
print(f"Project: {out / (NAME + '.kicad_pro')}  (open with: kicad '{out / (NAME + '.kicad_pro')}')")
