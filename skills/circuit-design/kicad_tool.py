#!/usr/bin/env python3
"""KiCad helper for Clippy Daemon's circuit-design skill. Wraps kicad-cli and boils its output down to
short text a small local model can read.

Usage: kicad_tool.py overview|check|nets '{"path": "...", ...}'
The JSON argument is what the model passed to the tool (see tools.json)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

GND = re.compile(r"^(/.*/)?/?[ADPS]?GND[A-Z0-9_]*$|^/?(V(SS|EE)[A-Z0-9_]*|0)$", re.I)
AUTO_NET = re.compile(r"^(Net-\(|unconnected-\()")


def fail(msg):
    print("Error: " + msg)
    sys.exit(1)


def cli(*args, timeout=300):
    if not shutil.which("kicad-cli"):
        fail("kicad-cli not found. Install KiCad 8 or newer (sudo dnf install -y kicad).")
    r = subprocess.run(["kicad-cli", *map(str, args)], capture_output=True, text=True, timeout=timeout)
    if r.returncode not in (0, 5):  # 5 = violations found with --exit-code-violations
        fail(f"kicad-cli {' '.join(map(str, args[:3]))} failed:\n{(r.stderr or r.stdout).strip()[-800:]}")
    return r


def find(path):
    """Resolve a folder / .kicad_pro / .kicad_sch / .kicad_pcb to (project name, sch, pcb)."""
    p = Path(path or ".").expanduser().resolve()
    if p.is_dir():
        pros = sorted(p.glob("*.kicad_pro")) or sorted(p.glob("*/*.kicad_pro"))
        if not pros:
            fail(f"no .kicad_pro in {p}. Pass the project file or its folder.")
        if len(pros) > 1:
            fail("several projects here, pass one: " + ", ".join(str(x) for x in pros))
        p = pros[0]
    if not p.exists():
        fail(f"{p} doesn't exist")
    if p.suffix not in (".kicad_pro", ".kicad_sch", ".kicad_pcb"):
        fail(f"{p.name} isn't a KiCad project, schematic or board file")
    base = p.with_suffix("")
    sch, pcb = base.with_suffix(".kicad_sch"), base.with_suffix(".kicad_pcb")
    return base.name, (sch if sch.is_file() else None), (pcb if pcb.is_file() else None)


def netlist(sch, tmp):
    out = Path(tmp) / "net.xml"
    cli("sch", "export", "netlist", "--format", "kicadxml", "-o", out, sch)
    root = ET.parse(out).getroot()
    parts = {}
    for c in root.iter("comp"):
        lib = c.find("libsource")
        parts[c.get("ref")] = {"value": c.findtext("value") or "", "footprint": c.findtext("footprint") or "",
                               "part": lib.get("part", "") if lib is not None else "",
                               "dnp": any(p.get("name") == "dnp" for p in c.iter("property"))}
    nets = {}
    for n in root.iter("net"):
        nets[n.get("name")] = [{"ref": x.get("ref"), "pin": x.get("pin"), "func": x.get("pinfunction") or "",
                                "type": x.get("pintype") or ""} for x in n.iter("node")]
    title = root.findtext("design/sheet/title_block/title") or ""
    rev = root.findtext("design/sheet/title_block/rev") or ""
    sheets = [s.get("name") for s in root.iter("sheet")]
    return parts, nets, title, rev, sheets


def pin_name(n):
    """KiCad writes pin functions as NAME_NUMBER for some symbols; show just NAME."""
    f = n["func"]
    if f.endswith("_" + n["pin"]):
        f = f[: -len(n["pin"]) - 1]
    return "" if f in ("", n["pin"]) else f


def node_str(n, parts):
    label = f"{n['ref']}.{n['pin']}"
    if pin_name(n):
        label += f"({pin_name(n)})"
    val = parts.get(n["ref"], {}).get("value")
    return label + (f" [{val}]" if val else "")


def design_notes(parts, nets):
    """Cheap heuristics that point a reviewer at likely mistakes. Not a substitute for ERC/DRC."""
    notes = []
    real = {r: p for r, p in parts.items() if not r.startswith("#")}
    no_fp = sorted(r for r, p in real.items() if not p["footprint"])
    if no_fp:
        notes.append(f"No footprint assigned: {', '.join(no_fp[:15])}" + (" ..." if len(no_fp) > 15 else ""))
    unann = sorted(r for r in real if "?" in r)
    if unann:
        notes.append(f"Not annotated (reference has '?'): {', '.join(unann[:15])}")
    generic = sorted(r for r, p in real.items() if p["value"].strip().upper() in ("", "R", "C", "L", "D", "~"))
    if generic:
        notes.append(f"Placeholder or missing value: {', '.join(generic[:15])}")
    lonely = sorted(n for n, nodes in nets.items() if len(nodes) == 1 and not AUTO_NET.match(n))
    if lonely:
        notes.append("Named nets with only one pin (label typo or missing wire?): " + ", ".join(lonely[:15]))

    # Decoupling: every IC power pin on a non-ground net should share that net with a capacitor
    # whose other side is ground.
    pin_nets = defaultdict(dict)
    for name, nodes in nets.items():
        for n in nodes:
            pin_nets[n["ref"]][n["pin"]] = name
    decoupled = set()
    for ref, pins in pin_nets.items():
        if ref.upper().startswith("C") and len(set(pins.values())) == 2:
            a, b = set(pins.values())
            if GND.match(a.split("/")[-1] or a):
                decoupled.add(b)
            elif GND.match(b.split("/")[-1] or b):
                decoupled.add(a)
    missing = defaultdict(set)
    for name, nodes in nets.items():
        if GND.match(name.split("/")[-1] or name) or name in decoupled:
            continue
        for n in nodes:
            if n["type"] == "power_in" and n["ref"].upper().startswith(("U", "IC")):
                missing[name].add(n["ref"])
    for name, refs in sorted(missing.items()):
        notes.append(f"No capacitor to ground found on power net {name} (used by {', '.join(sorted(refs))}); "
                     "check decoupling")

    # LEDs straight across a supply with no resistor in either of their nets
    for ref, p in real.items():
        if ref.upper().startswith(("D", "LED")) and "LED" in (p["part"] + p["value"]).upper():
            neighbours = {x["ref"] for net in set(pin_nets[ref].values()) for x in nets.get(net, [])}
            if not any(r.upper().startswith(("R", "Q", "U")) for r in neighbours - {ref}):
                notes.append(f"{ref} ({p['value']}) has no resistor, transistor or driver IC next to it; "
                             "check its current limiting")
    return notes


def overview(a):
    name, sch, pcb = find(a.get("path"))
    out = [f"Project: {name}"]
    with tempfile.TemporaryDirectory() as tmp:
        if sch:
            parts, nets, title, rev, sheets = netlist(sch, tmp)
            real = {r: p for r, p in parts.items() if not r.startswith("#")}
            out[0] += f"  ({title}{', rev ' + rev if rev else ''})" if title else ""
            out.append(f"Schematic: {sch}  ({len(sheets)} sheet{'s' * (len(sheets) != 1)}: {', '.join(sheets)})")
            out.append(f"Parts: {len(real)} · nets: {len(nets)}")
            groups = defaultdict(list)
            for r, p in real.items():
                groups[(p["value"], p["footprint"].split(":")[-1])].append(r)
            out.append("Bill of materials (qty  refs  value  footprint):")
            key = lambda r: (re.sub(r"\d+", "", r), int(re.sub(r"\D", "", r) or 0))
            for (val, fp), refs in sorted(groups.items(), key=lambda g: key(sorted(g[1], key=key)[0])):
                refs.sort(key=key)
                shown = ",".join(refs[:8]) + (f",+{len(refs) - 8}" if len(refs) > 8 else "")
                out.append(f"  {len(refs):>3}  {shown}  {val}  {fp or '(no footprint)'}")
            notes = design_notes(parts, nets)
            out.append("Worth a look:" if notes else "Worth a look: nothing obvious from the netlist.")
            out += ["  - " + n for n in notes]
        else:
            out.append("Schematic: none found")
        if pcb:
            f = Path(tmp) / "stats.json"
            cli("pcb", "export", "stats", "--format", "json", "-o", f, pcb)
            st = json.loads(f.read_text())
            b, comp, vias = st.get("board", {}), st.get("components", {}), st.get("vias", {})
            text = pcb.read_text(errors="replace")
            layers = len(re.findall(r'^\s*\(\d+\s+"[^"]+"\s+(signal|power|mixed|jumper)', text, re.M))
            out.append(f"Board: {pcb}")
            out.append(f"  {b.get('width', '?')} x {b.get('height', '?')}, {layers} copper layers, "
                       f"thickness {b.get('board_thickness', '?')}, outline {'yes' if b.get('has_outline') else 'MISSING'}")
            out.append(f"  footprints {comp.get('total', {}).get('total', '?')} "
                       f"(front {comp.get('total', {}).get('front', '?')}, back {comp.get('total', {}).get('back', '?')}), "
                       f"vias {sum(v for v in vias.values() if isinstance(v, int))}")
            out.append(f"  smallest: track {b.get('min_track_width', '?')}, clearance {b.get('min_track_clearance', '?')}, "
                       f"drill {b.get('min_drill_diameter', '?')}")
            if "(segment" not in text and "(arc" not in text:
                out.append("  The board has no tracks yet (not routed).")
        else:
            out.append("Board: none found (no .kicad_pcb yet)")
    out.append("Next: kicad_check runs ERC/DRC; kicad_nets shows what a part or net connects to.")
    print("\n".join(out))


def summarize(kind, violations, limit, sheet_of=None):
    if not violations:
        return [f"{kind}: no problems."]
    sev = Counter(v.get("severity", "?") for v in violations)
    types, desc = Counter(v.get("type", "?") for v in violations), {}
    for v in violations:
        d = v.get("description", "")
        while re.search(r"\([^()]*\)", d):  # drop per-item details like (net names), even nested ones
            d = re.sub(r"\s*\([^()]*\)", "", d)
        desc.setdefault(v.get("type", "?"), d)
    out = [f"{kind}: {len(violations)} problems ({', '.join(f'{n} {s}' for s, n in sev.most_common())})"]
    for t, n in types.most_common():
        out.append(f"  {n:>3} x {t}: {desc[t]}")
    out.append(f"  Examples (first {min(limit, len(violations))}):")
    order = sorted(violations, key=lambda v: v.get("severity") != "error")
    for v in order[:limit]:
        items = "; ".join(f"{i.get('description', '')} @({i.get('pos', {}).get('x', '?')},{i.get('pos', {}).get('y', '?')})"
                          for i in v.get("items", [])[:2])
        where = f" [sheet {sheet_of[id(v)]}]" if sheet_of and sheet_of.get(id(v), "/") != "/" else ""
        out.append(f"    [{v.get('severity', '?')}] {v.get('type', '')}: {items}{where}")
    return out


def check(a):
    name, sch, pcb = find(a.get("path"))
    which = str(a.get("which") or "all").lower()
    limit = max(1, min(int(a.get("limit") or 12), 60))
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        if which in ("erc", "all"):
            if not sch:
                out.append("ERC: skipped, no schematic.")
            else:
                f = Path(tmp) / "erc.json"
                cli("sch", "erc", "--format", "json", "--severity-error", "--severity-warning", "-o", f, sch)
                rep = json.loads(f.read_text())
                vs, where = [], {}
                for s in rep.get("sheets", []):
                    for v in s.get("violations", []):
                        vs.append(v)
                        where[id(v)] = s.get("path", "/")
                out += summarize("ERC (schematic)", vs, limit, where)
        if which in ("drc", "all"):
            if not pcb:
                out.append("DRC: skipped, no board file.")
            else:
                f = Path(tmp) / "drc.json"
                args = ["pcb", "drc", "--format", "json", "--severity-error", "--severity-warning", "-o", f]
                if sch:
                    args.append("--schematic-parity")
                if a.get("refill_zones"):
                    args.append("--refill-zones")
                cli(*args, pcb)
                rep = json.loads(f.read_text())
                out += summarize("DRC (board)", rep.get("violations", []), limit)
                out += summarize("Unrouted connections", rep.get("unconnected_items", []), min(limit, 5))
                if sch:
                    out += summarize("Schematic vs board mismatches (update PCB from schematic, F8)",
                                     rep.get("schematic_parity", []), min(limit, 5))
    out.append("Positions are in mm. Rule settings live in the .kicad_pro file (board setup).")
    print("\n".join(out))


def nets(a):
    name, sch, _ = find(a.get("path"))
    if not sch:
        fail("no schematic found")
    with tempfile.TemporaryDirectory() as tmp:
        parts, allnets, *_ = netlist(sch, tmp)
    out, part, want = [], str(a.get("part") or "").strip(), str(a.get("net") or "").strip()
    if part:
        p = next((r for r in parts if r.lower() == part.lower()), None)
        if not p:
            fail(f"no part {part}. Some refs: {', '.join(sorted(parts)[:20])}")
        info = parts[p]
        out.append(f"{p}: {info['value']} ({info['part']}), footprint {info['footprint'] or 'NONE'}")
        pins = []
        for n, nodes in allnets.items():
            for x in nodes:
                if x["ref"] == p:
                    others = [node_str(o, parts) for o in nodes if o is not x]
                    if len(nodes) > 12 or GND.match(n.split("/")[-1] or n):
                        others = [f"({len(nodes) - 1} other pins; use net={n} to list them)"]
                    pins.append((x, n, others))
        pins.sort(key=lambda t: int(re.sub(r"\D", "", t[0]["pin"]) or 0))
        for x, n, others in pins:
            fn = f" {pin_name(x)}" if pin_name(x) else ""
            to = ", ".join(others[:8]) + (f" +{len(others) - 8} more" if len(others) > 8 else "")
            out.append(f"  pin {x['pin']}{fn} ({x['type']}) -> {n}: {to or 'nothing else'}")
    elif want:
        hits = [n for n in allnets if n.lower() == want.lower() or n.split("/")[-1].lower() == want.lower()]
        hits = hits or [n for n in allnets if want.lower() in n.lower()]
        if not hits:
            fail(f"no net matching {want}")
        for n in hits[:10]:
            nodes = allnets[n]
            out.append(f"{n} ({len(nodes)} pins): " + ", ".join(node_str(x, parts) for x in nodes[:40]) +
                       (" ..." if len(nodes) > 40 else ""))
        if len(hits) > 10:
            out.append(f"... and {len(hits) - 10} more nets match; be more specific.")
    else:
        named = sorted(((n, v) for n, v in allnets.items() if not AUTO_NET.match(n)), key=lambda t: -len(t[1]))
        auto = len(allnets) - len(named)
        out.append(f"{len(allnets)} nets ({len(named)} named, {auto} auto-named). Named nets by size:")
        out += [f"  {n}: {len(v)} pins" for n, v in named[:60]]
        out.append("Pass part (e.g. U1) or net (e.g. VCC) to see connections.")
    print("\n".join(out))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("overview", "check", "nets"):
        fail(__doc__)
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except ValueError:
        fail("the second argument must be a JSON object")
    try:
        {"overview": overview, "check": check, "nets": nets}[sys.argv[1]](args)
    except subprocess.TimeoutExpired:
        fail("kicad-cli took too long")
