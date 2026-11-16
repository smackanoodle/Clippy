# Power

Start every design by listing each supply rail, its voltage, and the total current on it (add 50% margin).

## Linear regulators (LDOs, 7805, AMS1117)
- Heat: P = (Vin - Vout) x I. 12V -> 5V at 300mA = 2.1W, too much for a small package without a heatsink.
- Temperature: Tj = Tambient + P x theta_JA. Rough theta_JA: SOT-23-5 ~ 200 C/W, SOT-223 ~ 60-100 C/W (with copper),
  TO-220 without heatsink ~ 50-65 C/W. Keep Tj under ~100C. If it doesn't fit, use a buck converter.
- Dropout: Vin must be at least Vout + dropout. 7805/LM317 ~ 2V; AMS1117 ~ 1.1-1.3V; good LDOs 0.1-0.3V.
  Example: 3.3V from a Li-ion cell (down to 3.0V) needs a buck-boost or accepts low-battery dropout.
- Caps: use exactly what the datasheet says (some LDOs oscillate with ceramic output caps, others need them).
  Typical: 1-10uF in and out, close to the pins.
- Quiescent current matters for batteries (AMS1117 ~ 5mA always; MCP1700/HT7333 ~ 2-4uA).

## Switching regulators (buck = step down, boost = step up)
- Efficient (85-95%), but noisy and layout-sensitive. Use a module or copy the datasheet's reference layout exactly.
- Inductor: value from the datasheet; saturation current above the peak switch current; low DCR.
- Input cap right at VIN/GND pins; keep the switching loop (input cap, switch, diode/low FET) tiny; small SW node area.
- Feedback divider sets Vout; route its trace away from the inductor and SW node.
- Boost converters can't turn off: Vout = Vin - diode when disabled, unless the part has "true shutdown".

## Decoupling
- 100nF ceramic on EVERY power pin of every IC, as close to the pin as possible, with a short path to ground.
- Plus bulk 10uF (or more) per rail near where power enters the board and near big loads.
- MCUs and FPGAs: follow the datasheet (often 100nF per pin + 4.7-10uF per rail + 1uF on analog VDDA with a
  ferrite bead).

## Batteries
- Li-ion / LiPo: 4.2V full, 3.6-3.7V nominal, ~3.0V empty (never below ~2.5V). Needs a dedicated charger IC
  (TP4056, MCP73831) and a protection circuit (DW01 + FET, or a protected cell). Never charge in parallel without a
  balancing plan; never short (very high current, fire).
- Alkaline AA: 1.5V new, ~1.0V empty. NiMH: 1.2V. Coin cell CR2032: 3V, ~20mA max pulses, ~200mAh.
- Battery life (hours) = capacity (mAh) / average current (mA), times ~0.7 for real-world losses.

## USB power
- USB 2.0 port: 5V, 500mA (USB 3: 900mA). Vbus can be 4.4-5.25V.
- USB-C sink (device): 5.1k resistor from EACH CC pin to GND (two separate resistors), or you get no power from
  C-to-C cables. More than 5V needs a PD controller chip.
- Add a fuse/PTC and ESD protection on Vbus; bulk capacitance on Vbus is limited (10uF typical) for hot-plug.

## Protection
- Reverse polarity: series Schottky diode (simple, loses ~0.3-0.5V), or a P-MOSFET in the + line (gate to GND via
  resistor, zener gate-source if Vin > Vgs max; almost no loss). Or an "ideal diode" IC.
- Overcurrent: fuse or resettable PTC sized at about 1.5-2x normal current.
- Overvoltage / transients on external inputs: TVS diode across the input (working voltage just above normal).
- Inrush: big capacitor banks on hot-plugged supplies need soft start or a load switch.

## Ground
- One ground for the whole board in most designs (a solid plane). Analog and digital grounds are joined, not split,
  unless the datasheet requires it; separate them by placement instead.
- Power ground return currents (motors, LEDs strips) should not flow under sensitive analog parts.

## Mains (110/230V AC) - dangerous
- Use a certified enclosed AC-DC module (e.g. HLK-PM01 class, Mean Well IRM) rather than designing the mains part.
- Needs fuses, creepage/clearance gaps (several mm, slots in the PCB), and an enclosure. Recommend an experienced
  person review anything that touches mains.
