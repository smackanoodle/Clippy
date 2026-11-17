#!/usr/bin/env python3
"""Design a rectangular PCB coil antenna for a 13.56 MHz NFC tag chip and write it as a KiCad footprint.

The coil is a net-tie footprint (pads 1 and 2 joined by the spiral's copper), so DRC accepts the coil "shorting"
the chip's two antenna pins. Pad 1 = outer end (SMD, F.Cu, left of the coil). Pad 2 = inner end, a plated hole in
the middle: route it out with a B.Cu track under the turns, then a via back up next to pad 1.

Inductance: Greenhouse method (self-inductance of every straight segment + mutual inductance of every pair of
parallel segments, 35 um copper). Expect +-10% against the real board; leave pads for a tuning capacitor.

Usage: nfc_coil.py '{"out": "~/kicad/tag/Coil.pretty", "width": 40, "height": 25, "ic_cap_pF": 28.5}'
Optional: "trace" 0.3, "gap" 0.3 (mm), "turns" (fixed), "freq_MHz" 13.56, "name" "NFC_Coil", "check": true
(only print the design, write nothing)."""
import json
import math
import sys
import uuid
from pathlib import Path

MU = 4e-7 * math.pi
T_CU = 0.035e-3  # 1 oz copper


def g(u, d):
    return u * math.asinh(u / d) - math.sqrt(u * u + d * d)


def mutual(a1, a2, b1, b2, d):
    """Mutual inductance (H) of two parallel filaments spanning [a1,a2] and [b1,b2] along one axis, d apart (m)."""
    return 1e-7 * (g(a2 - b1, d) - g(a2 - b2, d) - g(a1 - b1, d) + g(a1 - b2, d))


def self_l(length, width):
    return 2e-7 * length * (math.log(2 * length / (width + T_CU)) + 0.50049 + (width + T_CU) / (3 * length))


def spiral(w, h, n, p, inner_jog):
    """Centre-line points (mm) of a clockwise rectangular spiral, outer start at the top-left corner, then a short
    jog into the middle where the via sits. Origin = coil centre."""
    L, T, R, B = -w / 2, -h / 2, w / 2, h / 2
    pts = [(L, T)]
    for k in range(n):
        pts += [(R - k * p, T + k * p), (R - k * p, B - k * p), (L + k * p, B - k * p), (L + k * p, T + (k + 1) * p)]
    x, y = pts[-1]
    pts += [(x + inner_jog, y), (x + inner_jog, y + inner_jog)]
    return pts


def inductance(pts, width_mm):
    segs = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if (x1, y1) != (x2, y2):
            segs.append(((x1 / 1e3, y1 / 1e3), (x2 / 1e3, y2 / 1e3)))
    width = width_mm / 1e3
    total = sum(self_l(math.dist(a, b), width) for a, b in segs)
    for i, (a, b) in enumerate(segs):
        for c, d in segs[i + 1:]:
            ha, hc = a[1] == b[1], c[1] == d[1]
            if ha != hc:
                continue  # perpendicular segments don't couple
            ax = 0 if ha else 1  # coordinate along the segment
            off = abs(a[1 - ax] - c[1 - ax])
            if off < 1e-9:
                continue  # collinear pieces (only the short jog); negligible
            s1, s2, t1, t2 = a[ax], b[ax], c[ax], d[ax]
            sign = 1 if (s2 - s1) * (t2 - t1) > 0 else -1
            m = mutual(min(s1, s2), max(s1, s2), min(t1, t2), max(t1, t2), off)
            total += 2 * sign * m
    return total


def design(a):
    f = float(a.get("freq_MHz") or 13.56) * 1e6
    c_ic = float(a.get("ic_cap_pF") or 28.5) * 1e-12
    w, h = float(a["width"]), float(a["height"])
    tr, gap = float(a.get("trace") or 0.3), float(a.get("gap") or 0.3)
    p = tr + gap
    target = 1 / ((2 * math.pi * f) ** 2 * c_ic)
    jog = max(1.2, tr + 0.9)
    options = []
    max_n = int((min(w, h) / 2 - 3) / p)  # keep at least ~3 mm open in the middle for the via
    for n in range(1, max(1, max_n) + 1):
        options.append((n, inductance(spiral(w, h, n, p, jog), tr)))
    if a.get("turns"):
        n = int(a["turns"])
        chosen = (n, inductance(spiral(w, h, n, p, jog), tr))
    else:
        below = [o for o in options if o[1] <= target]
        chosen = below[-1] if below else options[0]
    n, L = chosen
    f0 = 1 / (2 * math.pi * math.sqrt(L * c_ic))
    c_ext = max(0.0, 1 / ((2 * math.pi * f) ** 2 * L) - c_ic)
    e12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
    cands = [v * 10 ** k for k in range(0, 3) for v in e12]
    c_pick = min(cands, key=lambda v: abs(v - c_ext * 1e12)) if c_ext * 1e12 >= 0.8 else 0
    f_tuned = 1 / (2 * math.pi * math.sqrt(L * (c_ic + c_pick * 1e-12)))
    return dict(n=n, L=L, target=target, f0=f0, c_ext=c_ext, c_pick=c_pick, f_tuned=f_tuned, w=w, h=h, tr=tr,
                gap=gap, p=p, jog=jog, options=options, max_n=max_n)


def footprint(d, name):
    pts = spiral(d["w"], d["h"], d["n"], d["p"], d["jog"])
    tr, w, h = d["tr"], d["w"], d["h"]
    lx = -w / 2 - 1.6  # pads sit 1.6 mm left of the coil's outer edge
    top = -h / 2
    via = pts[-1]
    U = lambda: str(uuid.uuid4())  # noqa: E731
    line = lambda a, b, layer: (f'\t(fp_line (start {a[0]:.4f} {a[1]:.4f}) (end {b[0]:.4f} {b[1]:.4f}) '  # noqa: E731
                                f'(stroke (width {tr}) (type solid)) (layer "{layer}") (uuid "{U()}"))')
    out = [f'(footprint "{name}"', '\t(version 20260206)', '\t(generator "clippy_nfc_coil")', '\t(layer "F.Cu")',
           f'\t(descr "13.56 MHz NFC PCB coil, {d["n"]} turns, {w}x{h} mm, trace {tr} gap {d["gap"]} mm, '
           f'est. {d["L"] * 1e6:.2f} uH")', '\t(tags "NFC antenna coil net tie")']
    for prop, val, y, layer in (("Reference", "REF**", top - 1.5, "F.SilkS"), ("Value", name, h / 2 + 1.5, "F.Fab")):
        out.append(f'\t(property "{prop}" "{val}" (at {lx} {y:.3f} 0) (layer "{layer}") (uuid "{U()}") '
                   '(effects (font (size 1 1) (thickness 0.15))))')
    out += ['\t(attr smd exclude_from_pos_files exclude_from_bom)', '\t(net_tie_pad_groups "1, 2")']
    out += [line(a, b, "F.Cu") for a, b in zip(pts, pts[1:]) if a != b]
    out.append(line((lx, top), pts[0], "F.Cu"))            # pad 1 -> outer start
    out.append(f'\t(pad "1" smd roundrect (at {lx} {top:.4f}) (size 1.0 1.0) (layers "F.Cu" "F.Mask") '
               f'(roundrect_rratio 0.25) (uuid "{U()}"))')
    out.append(f'\t(pad "2" thru_hole circle (at {via[0]:.4f} {via[1]:.4f}) (size 0.8 0.8) (drill 0.3) '
               f'(layers "*.Cu") (remove_unused_layers no) (uuid "{U()}"))')
    cx1, cy1, cx2, cy2 = lx - 0.75, top - 0.75, w / 2 + 0.5, h / 2 + 0.5
    for layer, m in (("F.CrtYd", 0), ("F.Fab", -0.25)):
        out.append(f'\t(fp_rect (start {cx1 - m:.3f} {cy1 - m:.3f}) (end {cx2 + m:.3f} {cy2 + m:.3f}) '
                   f'(stroke (width 0.05) (type solid)) (fill no) (layer "{layer}") (uuid "{U()}"))')
    out.append(")")
    return "\n".join(out) + "\n"


def main(a):
    d = design(a)
    print(f"Target inductance for {float(a.get('ic_cap_pF') or 28.5)} pF at "
          f"{float(a.get('freq_MHz') or 13.56)} MHz: {d['target'] * 1e6:.2f} uH")
    print(f"Coil {d['w']} x {d['h']} mm, trace {d['tr']} mm, gap {d['gap']} mm: " +
          ", ".join(f"{n}t={L * 1e6:.2f}uH" for n, L in d["options"]))
    if d["L"] > d["target"] * 1.02:
        print(f"WARNING: even {d['n']} turn(s) is above target; use a smaller coil or wider spacing.")
    print(f"Chosen: {d['n']} turns, about {d['L'] * 1e6:.2f} uH -> resonance {d['f0'] / 1e6:.2f} MHz with the chip alone.")
    if d["c_pick"]:
        print(f"Tuning capacitor across the coil: {d['c_ext'] * 1e12:.1f} pF needed -> fit {d['c_pick']:g} pF C0G "
              f"(gives {d['f_tuned'] / 1e6:.2f} MHz). Leave its pads anyway: the real coil differs by ~10%.")
    else:
        print("No tuning capacitor needed; still leave 0402 pads across the coil (not fitted) for trimming.")
    if d["n"] >= d["max_n"]:
        print("Note: the coil is full; the via needs ~3 mm open in the middle.")
    if a.get("check"):
        return
    name = str(a.get("name") or "NFC_Coil")
    out = Path(str(a.get("out") or "Coil.pretty")).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{name}.kicad_mod"
    f.write_text(footprint(d, name))
    via = spiral(d["w"], d["h"], d["n"], d["p"], d["jog"])[-1]
    print(f"Wrote {f}. Origin = coil centre. Pad 1 (outer end) at ({-d['w'] / 2 - 1.6:.2f}, {-d['h'] / 2:.2f}); "
          f"pad 2 (inner end, plated hole) at ({via[0]:.2f}, {via[1]:.2f}). Route pad 2 out on B.Cu, straight left "
          f"under the turns, to a via outside the coil.")
    print("Keep ground pours, tracks and metal out of the coil area and ~3 mm around it.")


if __name__ == "__main__":
    try:
        main(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
    except (ValueError, KeyError) as e:
        print(f"Error: {e}\n{__doc__}")
