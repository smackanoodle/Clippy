# Building blocks

## Microcontroller pin driving a load
MCU pins give only a few mA (often 4-20mA, check the datasheet, and a total limit for all pins).
LEDs: through a resistor is fine. Anything bigger (motors, relays, LED strips, buzzers, solenoids): use a transistor.

## NPN transistor as a low-side switch (e.g. 2N3904, BC547, MMBT3904)
Load from +V to collector, emitter to GND, MCU pin -> base resistor -> base.
- Make it saturate: Ib = Ic / 10 (forced gain of 10-20, not the datasheet hFE).
- Rb = (Vpin - 0.7V) / Ib. Example: 50mA load, 3.3V pin: Ib = 5mA, Rb = 2.6V / 5mA = 520 -> 470 ohm.
  A 200mA load would need Ib = 20mA, more than most pins give: use a MOSFET instead.
- Add 10k-100k from base to emitter so it stays off while the MCU boots.
- Small-signal BJTs: about 100-200mA max. Check Vce(sat) heat: P = Ic x Vce(sat).

## N-channel MOSFET low-side switch (best general choice)
Load from +V to drain, source to GND, MCU pin -> 10-100 ohm -> gate, 100k gate to source (pull-down).
- Must be "logic level": Rds(on) is specified at Vgs = 2.5V (for 3.3V MCUs) or 4.5V (5V MCUs). The Vgs(th) number
  is NOT the turn-on voltage, it's where it barely starts conducting. Examples: AO3400 (SOT-23, ~5A),
  IRLML6344, IRLZ44N (TO-220, 5V logic). Not the IRF540/IRFZ44 (need 10V).
- Heat: P = I^2 x Rds(on). SOT-23 handles ~0.3-0.5W.
- Fast PWM of big MOSFETs needs a gate driver IC.

## High-side switching
Switching the + side (when the load must keep its ground): P-channel MOSFET with source to +V and gate pulled to
+V by 10k-100k; turn on by pulling the gate low with an NPN/N-MOSFET. If +V is above the MCU voltage, the MCU can't
drive the P-FET gate directly. Check Vgs max (often +-12V or +-20V); above it add a zener from gate to source.

## Inductive loads: relays, motors, solenoids
- Flyback diode across the coil, cathode to +V (1N4148 for small relays, 1N4007/Schottky for motors/solenoids).
  Without it the switch-off spike (tens to hundreds of volts) kills the transistor.
- Relay coil current is typically 30-100mA at 5V: needs a transistor. Relay contacts have their own ratings
  (AC vs DC differ; DC is much lower).
- Motors: add 100nF across the motor terminals; use an H-bridge driver IC (e.g. DRV8833, TB6612) for direction.
  Stall current can be 5-10x running current.

## RC filter
Low-pass: R in series, C to ground. Cutoff fc = 1 / (2 x pi x R x C).
Example: 1k and 100nF -> 1.6kHz. Use it for noisy sensor lines, PWM-to-voltage (fc << PWM frequency), ADC inputs.

## Op-amps
- Non-inverting gain = 1 + Rf/Rg. Inverting gain = -Rf/Rin. Buffer (follower): output to minus input, gain 1.
- Output and input range: classic parts (LM358, LM741) can't reach the supply rails; on a single 3.3V/5V supply
  use "rail-to-rail input/output" parts (e.g. MCP6002, OPA340-class).
- Bandwidth: gain x bandwidth is about constant (GBW). Gain 100 on a 1MHz GBW part = 10kHz.
- Comparators are different parts; don't use an op-amp as a comparator unless you know why.
- 100nF decoupling on each op-amp supply pin. Never leave unused op-amp channels floating: wire as a follower
  to a mid-rail voltage.

## Crystals and clocks
- Load capacitors: C = 2 x (CL - Cstray), Cstray ~ 3-5pF. CL = 12pF -> about 15-18pF each; CL = 18pF -> 27pF.
- Crystal and its caps go right next to the MCU pins, with ground under them and no signals crossing.
- Many MCUs have an internal oscillator; USB and accurate UART baud rates usually need a crystal (or a part with
  crystal-less USB).

## Level shifting
- 5V output into 3.3V input: only if the input is "5V tolerant"; else a divider (e.g. 1k/2k) or a buffer.
- 3.3V output into 5V input: works for TTL-level inputs (VIH 2.0V, e.g. 74HCT/AHCT), not for 5V CMOS (VIH 3.5V).
- Bidirectional (I2C): BSS138 MOSFET shifter with pull-ups on both sides, or a dedicated IC (PCA9306, TXS0102).

## Reset, enable, boot pins
Never leave them floating: pull-up/down as the datasheet says (often 10k plus 100nF on reset). Boot-mode pins
(ESP32 GPIO0, STM32 BOOT0) decide whether the chip runs your program.
