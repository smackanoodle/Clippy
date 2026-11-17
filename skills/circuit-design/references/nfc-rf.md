# NFC and simple RF

## How an NFC tag works
- The phone's coil and the tag's coil form a loosely coupled transformer at 13.56 MHz. The tag's coil + the
  chip's internal capacitor make a resonant circuit; the phone's field powers the chip (no battery needed).
- Resonance: f = 1 / (2 x pi x sqrt(L x C)). For 13.56 MHz: L = 1 / ((2 x pi x 13.56e6)^2 x C).
  ST25DV / ST25DVxxKC: 28.5 pF -> 4.83 uH. NXP NTAG21x: 50 pF -> 2.75 uH. NTAG I2C plus: 50 pF.
- Tune slightly HIGH (13.56-14.5 MHz): metal, hands and the phone pull the frequency down. An external C0G capacitor
  across the coil lowers the frequency; always leave 0402 pads for one, the real coil differs by ~10%.
- Tag chips: ST25DV04KC (I2C + RF, so a microcontroller can read what the phone wrote; ISO 15693, works with
  Android and iPhone), NXP NTAG213/215/216 (RF only, ISO 14443A, the most phone-friendly), NTAG I2C plus (I2C + RF).

## Designing the coil (use the nfc_coil tool)
- Bigger coil = longer read range. Typical: 25-50 mm per side, 3-10 turns, 0.2-0.5 mm traces and gaps.
- The tool computes inductance (Greenhouse method) and writes a net-tie footprint: pad 1 outer end, pad 2 inner end.
- The inner end has to cross the turns: a plated hole in the middle, a track on the other layer under the turns,
  and a via outside. Nothing else may cross the coil.
- Keep copper pours, ground planes, batteries and metal at least 3-5 mm from the coil and never under it; a ground
  plane under the coil kills the field (eddy currents). On metal surfaces you need a ferrite sheet.
- Keep the two antenna tracks short, side by side, and away from other signals.

## Testing a built tag
- Phone apps: NXP TagInfo (read everything), NFC Tools (write NDEF: text, URL, Wi-Fi), ST25 NFC Tap (ST chips).
- Poor range = mistuned: try the next tuning capacitor values (e.g. 0, 2.2, 3.9, 5.6 pF) and keep the best.
  With a VNA or a NanoVNA and a pickup loop you can measure the resonance directly.
- ST25DV: the I2C side needs VCC (1.8-5.5V) and pull-ups (on the host); the RF side works without VCC.

## Other RF basics (antennas, Wi-Fi, BLE, LoRa)
- Use a certified module (ESP32, nRF52 modules, RFM95) with its antenna; copy its datasheet's keep-out area (no
  copper under or near the antenna, usually at the board edge).
- Chip antennas and RF traces need impedance-controlled 50 ohm lines and a matching network (pi pad: 0402 pads for
  series/shunt parts) tuned on the real board.
- 2.4 GHz trace length matters: keep RF lines short; ground stitching vias along both sides of the RF line.
