# Interfaces and signals

## Logic levels
- A 3.3V chip's inputs usually tolerate at most VCC + 0.3V (3.6V). 5V on them damages them unless the pin is marked
  "5V tolerant" (FT). See building-blocks.md for level shifting.
- Never drive an input of an unpowered chip from a powered one: current flows through its protection diodes and can
  power it partially ("back-powering"). Add series resistors (1k-10k) or use buffers with power-off protection
  (Ioff, e.g. 74LVC).

## Microcontroller pins
- Per-pin current: check the datasheet (e.g. ATmega328P 20mA recommended, 40mA absolute max; RP2040 configurable
  2-12mA; ESP32 ~20-40mA; STM32 ~8-20mA) and the total per package.
- Analog pins need a clean reference: decouple VREF/AVDD; keep digital signals away.
- Pins that are used as outputs at boot, or decide boot mode, can't have arbitrary loads: check the pin table.

## I2C
- Open-drain: needs ONE pull-up on SDA and one on SCL per bus (not per device).
- Values: 4.7k for 100kHz, 2.2k for 400kHz, at 3.3V. Lower values for long wires/many devices (bus capacitance
  limit 400pF). Pull up to the lower voltage when devices differ (or level-shift).
- Every device on a bus needs a different address; check address pins (A0/A1/A2) are tied, not floating.
- Off-board cables: keep short (< ~1m), or use a buffer (P82B715, PCA9615).

## SPI
- Shared SCK/MOSI/MISO, one CS per device. Pull CS high (10k) so devices stay deselected during boot.
- Fast clocks (> ~10MHz) want short traces and a 22-33 ohm series resistor at the driver.

## UART
- TX goes to RX and RX to TX. Both sides must agree on voltage (RS-232 ports are +-12V: need a MAX3232-class chip).
- A 1k series resistor on RX/TX protects against misconnection; USB-UART chips (CH340, CP2102) for PC links.

## USB 2.0
- D+ and D- are a 90 ohm differential pair: route together, same length, no stubs, over solid ground.
- Usually no series resistors needed with modern MCUs (check datasheet; some want 22-27 ohm).
- ESD protection array at the connector (e.g. USBLC6-2SC6, TPD2E2U06) between connector and chip.
- USB-C: CC resistors (power.md). Connect both D+ pins together and both D- pins together.

## ADC inputs
- Source impedance limit (often ~10k): above it, add a buffer op-amp or a 10-100nF cap at the pin.
- Keep the input inside 0..VREF; protect with a series resistor (1k-10k) plus clamp or the pin's own diodes (limit
  current to ~1mA).
- Resolution: step = VREF / 2^bits (3.3V, 12-bit -> 0.8mV), but noise is usually larger than one step.

## Connectors to the outside world (anything a person or cable can touch)
- ESD: TVS diode or ESD array right at the connector, before any trace runs into the board.
- Series resistor (22-100 ohm for fast signals, up to 1k-10k for slow ones) to limit fault currents.
- Ask "what if someone plugs the wrong thing in, or shorts this pin to ground or to the supply?" The answer should be
  "nothing breaks".
- Long cables to sensors: twisted pairs, slower edges, sometimes differential (RS-485, CAN).

## Sensors and modules
- Read the module's actual operating voltage (many "5V" breakout boards have a 3.3V regulator and 3.3V logic; some
  don't).
- Check current peaks: ESP32/ESP8266 Wi-Fi peaks ~ 300-500mA; GSM modems ~2A peaks (need a big cap, 470-1000uF).
- Analog sensors: route away from switching regulators and motor wires.

## Timing and signal integrity (advanced)
- A trace starts acting like a transmission line when it's longer than about 1/6 of the edge's travel distance:
  ~15cm per ns on FR4, so a 1ns edge -> ~2.5cm. Then you need impedance-controlled traces and termination.
- Common impedances: 50 ohm single-ended (RF, many high-speed), 90 ohm differential (USB), 100 ohm differential
  (Ethernet, LVDS, HDMI ~100). The board house's stackup calculator gives the trace width.
- Series termination: 22-33 ohm right at the driver for fast single-ended clocks and data.
