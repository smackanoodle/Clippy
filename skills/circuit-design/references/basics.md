# Basics

## Ohm's law and power
- V = I x R, I = V / R, R = V / I. Power P = V x I = I^2 x R = V^2 / R.
- Series resistors add: R = R1 + R2. Parallel: R = (R1 x R2) / (R1 + R2).
- Series capacitors combine like parallel resistors; parallel capacitors add.
- Units: 1 mA = 0.001 A, 1k = 1000 ohm, 1 uF = 1000 nF = 1,000,000 pF.

## LEDs (always need current limiting)
R = (Vsupply - Vf) / I_LED, then pick the next standard value up.
| Colour | Vf (typical) | 5V, 10mA | 3.3V, 5mA |
|---|---|---|---|
| Red / orange | 1.8-2.2V | 300 -> 330 ohm | 260 -> 270 ohm |
| Yellow / yellow-green | 2.0-2.2V | 300 -> 330 ohm | 240 -> 270 ohm |
| True green / blue / white | 2.8-3.3V | 200 -> 220 ohm | too close to 3.3V: use 5V or a driver |
- Indicator LEDs are bright at 2-5mA; 20mA is usually the maximum, not the target.
- Resistor power: P = I^2 x R (10mA through 330 ohm = 0.033W, fine).
- LEDs in parallel need one resistor each. In series, add the Vf values.
- LED pin 1 in KiCad is the cathode (K, the bar, the short leg, flat side of the case).

## Voltage divider
Vout = Vin x R2 / (R1 + R2) (R2 is the bottom resistor, to ground).
- Only for signals (e.g. sensing a battery with an ADC), never to power a load: the output sags under load.
- Keep the load current < 1/10 of the divider current. 10k-100k is typical; higher wastes less power but is
  noisier and too weak for many ADCs (add 100nF from the output to ground).

## Resistors
- Power rating: 0402 1/16W, 0603 1/10W, 0805 1/8W, 1206 1/4W, through-hole small 1/4W. Use at most half of it.
- Tolerance: 1% is standard and cheap now. Voltage limit matters above ~50V (0603 ~ 75V).
- Standard values (E12): 10 12 15 18 22 27 33 39 47 56 68 82, times 1, 10, 100, 1k, 10k, 100k.
  E24 adds 11 13 16 20 24 30 36 43 51 62 75 91.

## Capacitors
- Voltage rating: ceramic at least 2x the voltage it sees (they lose capacitance with DC voltage: a 10uF 6.3V
  0603 may be only 3-4uF at 5V); electrolytic/tantalum at least 1.5-2x.
- Ceramic dielectrics: C0G/NP0 stable (filters, timing, crystals, small values); X7R/X5R for decoupling and bulk;
  avoid Y5V/Z5U.
- Electrolytic and tantalum are polarised: + to the higher voltage, or they fail (tantalum can catch fire).
- Time constant tau = R x C. An RC charges to 63% in 1 tau, ~99% in 5 tau.

## Pull-up and pull-down resistors
A digital input that nothing drives "floats" and reads random values.
- Pull-up (to VCC) makes it read 1 by default; a button to GND pulls it to 0 when pressed.
- Typical values: 10k for buttons and enable/reset pins, 4.7k-2.2k for I2C (see interfaces.md), 100k when
  power matters. Many MCUs have internal pull-ups (~20-50k), fine for buttons.
- Unused CMOS inputs: tie to GND or VCC (or set as outputs in firmware), never leave floating.

## Buttons and switches
- Mechanical contacts bounce for ~1-10ms: debounce in software, or RC (10k + 100nF) into a Schmitt-trigger input.
- Switch current and voltage ratings matter for power switching (tiny tact switches: ~50mA).

## Wires and connectors
- Each connector pin has a current rating (0.1" headers ~ 2-3A; JST-PH ~ 2A; USB-C power pins 5A only with e-marked
  cables). Put power and ground on more than one pin if near the limit.
- Mark polarity on the silkscreen and use keyed connectors for power so it can't be plugged in backwards.

## Measuring sanity
- Total current of the circuit decides the supply, the regulator and track widths. Add it up early.
- A circuit "working on the bench" is not proof: check worst case (hot, cold, battery low/full, tolerances).
