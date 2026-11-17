#!/usr/bin/env python3
"""Find JLCPCB/LCSC parts for a KiCad design.

1. The JLCPCB KiCad Library (CDFER, installed in KiCad as PCM_JLCPCB-*): JLC's Basic and Preferred parts with
   ready KiCad symbols and footprints. Offline. Stock and price are from the library's release date.
2. jlcsearch.tscircuit.com (online, public): the wider JLC catalogue, including Extended parts. Its Basic flag is
   not reliable, so treat anything it lists as Extended unless the library above has the same LCSC number.

Usage: jlc_parts.py '{"query": "100nF 0402", "online": false, "limit": 12}'   or a LCSC number as the query."""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

LIB = Path("~/.local/share/kicad/10.0/3rdparty/symbols/com_github_CDFER_JLCPCB-Kicad-Library").expanduser()
CACHE = Path("~/.cache/clippy/jlc_library.json").expanduser()
FIELDS = ("Value", "Footprint", "LCSC", "Stock", "Price", "Class", "Description", "Part", "Manufacturer", "Datasheet")


def library():
    """Every top-level symbol of the library with its fields, cached until the library changes."""
    files = sorted(LIB.glob("*.kicad_sym"))
    if not files:
        return []
    stamp = max(f.stat().st_mtime for f in files)
    try:
        c = json.loads(CACHE.read_text())
        if c["stamp"] == stamp:
            return c["parts"]
    except (OSError, ValueError, KeyError):
        pass
    parts = []
    for f in files:
        cur = None
        for line in f.read_text(errors="replace").splitlines():
            m = re.match(r'^\t\(symbol "(.*)"\s*$', line)
            if m:
                cur = {"symbol": f"PCM_{f.stem}:{m.group(1)}"}
                parts.append(cur)
                continue
            m = re.match(r'^\t\t\(property "([^"]+)" "(.*)"\s*$', line)
            if cur is not None and m and m.group(1) in FIELDS:
                cur[m.group(1)] = m.group(2)
    parts = [p for p in parts if p.get("LCSC")]
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({"stamp": stamp, "parts": parts}))
    return parts


def words(q):
    return [w for w in re.split(r"[\s,]+", q.lower().replace("ohm", "").replace("ω", "")) if w]


def norm(text):
    # match "4.7k" against "4.7kΩ" and "100nF" against "100nF"
    return text.lower().replace("ω", "").replace("ohm", "")


def local(q, limit):
    ws, lcsc = words(q), q.strip().upper()
    hits = []
    for p in library():
        if re.fullmatch(r"C\d+", lcsc):
            if p["LCSC"].upper() == lcsc:
                hits.append(p)
            continue
        hay = norm(" ".join([p["symbol"]] + [p.get(k, "") for k in FIELDS]))
        if all(w in hay for w in ws):
            hits.append(p)
    hits.sort(key=lambda p: (p.get("Class", "") != "Basic Component", -int(p.get("Stock") or 0)))
    return hits[:limit]


CAP = re.compile(r"^(\d+(?:\.\d+)?)(p|n|u|µ|m)f$")
RES = re.compile(r"^(\d+(?:\.\d+)?)(r|k|m)?(\d*)$")  # 4.7k, 4k7, 330, 1m (megaohm), 0r
PKG = re.compile(r"^(0201|0402|0603|0805|1206|1210|2512)$")


def value_search(q):
    """'3.9pF 0402' -> ('capacitors', {...}); '4.7k 0603 resistor' -> ('resistors', {...}); else None.
    The service's text search can't find small values like 3.9pF, but its value filters can."""
    ws = words(q)
    pkg = next((w for w in ws if PKG.match(w)), None)
    for w in ws:
        m = CAP.match(w)
        if m:
            mult = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3}[m.group(2)]
            return "capacitors", {"capacitance": f"{float(m.group(1)) * mult:.4g}", **({"package": pkg} if pkg else {})}
    if pkg or "resistor" in ws:
        for w in ws:
            m = RES.match(w)
            if m and not PKG.match(w) and (m.group(2) or "resistor" in ws):
                mult = {"r": 1, "k": 1e3, "m": 1e6, None: 1}[m.group(2)]
                val = float(m.group(1) + ("." + m.group(3) if m.group(3) else "")) * mult
                return "resistors", {"resistance": f"{val:g}", **({"package": pkg} if pkg else {})}
    return None


def online(q, limit):
    def get(params, kind="components"):
        url = f"https://jlcsearch.tscircuit.com/{kind}/list.json?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "clippy-daemon-kicad-skill"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read()).get(kind) or []
    vs = value_search(q)
    if vs:
        try:
            rows = get(vs[1], vs[0])
        except Exception as e:  # noqa: BLE001
            return None, str(e)
        for c in rows:
            c.setdefault("description", " ".join(str(c.get(k) or "") for k in (
                "temperature_coefficient", "voltage_rating", "tolerance_fraction", "power_watts")))
            c.setdefault("price", f"1-:{c.get('price1')}" if c.get("price1") else "")
        rows.sort(key=lambda c: -(c.get("stock") or 0))
        return rows[:limit], None
    def exact(rows):  # the service matches loosely ("3.9pF" also finds 9pF); keep rows with every word
        return [c for c in rows if all(re.search(r"(?<![\d.])" + re.escape(w), norm(
            f"C{c['lcsc']} {c['mfr']} {c['package']} {c['description']}")) for w in words(q))]
    try:
        res = exact(get({"search": q, "limit": 100}))
        if not res and len(words(q)) > 1:  # the service matches phrases; search one word, filter the rest here
            res = exact(get({"search": words(q)[0], "limit": 300}))
    except Exception as e:  # noqa: BLE001 - report any network problem as text
        return None, str(e)
    res.sort(key=lambda c: -(c.get("stock") or 0))
    return res[:limit], None


METRIC = {"0201": "0603", "0402": "1005", "0603": "1608", "0805": "2012", "1206": "3216", "1210": "3225",
          "2512": "6332"}


def add_line(lcsc, mpn, text, package, symbol=None, footprint=None):
    """A ready-to-paste sch.py call. Resistors and capacitors use KiCad's stock symbols and footprints."""
    t = text.lower()
    kind = "C" if "capacitor" in t and "array" not in t and "network" not in t else (
        "R" if "resistor" in t and "array" not in t and "network" not in t else None)
    pkg = package if package in METRIC else None
    if kind and pkg:
        val = re.search(r"(\d+(?:\.\d+)?\s?(?:[pnuµ]F|[kM]?Ω))", text)
        sym, fp = f"Device:{kind}", (f"Capacitor_SMD:C_{pkg}_{METRIC[pkg]}Metric" if kind == "C"
                                     else f"Resistor_SMD:R_{pkg}_{METRIC[pkg]}Metric")
        value = val.group(1).replace("Ω", "").replace(" ", "") if val else "?"
        return f's.add("{sym}", "{kind}?", (X, Y), value="{value}", footprint="{fp}", fields={{"LCSC": "{lcsc}", "MPN": "{mpn}"}})'
    if symbol and footprint:
        return f's.add("{symbol}", "U?", (X, Y), footprint="{footprint}", fields={{"LCSC": "{lcsc}", "MPN": "{mpn}"}})'
    return f'fields={{"LCSC": "{lcsc}", "MPN": "{mpn}"}}  (pick a KiCad symbol and a footprint matching {package})'


def price1(p):
    m = re.match(r"\s*[\d-]+:([\d.]+)", str(p or ""))
    return f"${float(m.group(1)):.4f}" if m else "?"


def main(a):
    q = str(a.get("query") or "").strip()
    if not q:
        print("Error: give a query, e.g. '100nF 0402', '4.7k 0603', 'ST25DV', or an LCSC number like C1525")
        return
    limit = max(1, min(int(a.get("limit") or 12), 40))
    out = []
    hits = [] if a.get("online") else local(q, limit)
    if hits:
        out.append(f"JLC Basic/Preferred parts in KiCad's JLCPCB library (no setup fee; stock as of the library "
                   f"release, check before ordering):")
        for p in hits:
            cls = (p.get("Class") or "?").replace(" Component", "")
            out.append(f"  {p['LCSC']}  {cls:<9}  {p.get('Description', p.get('Value', ''))[:70]}  "
                       f"stock {p.get('Stock', '?')}  {p.get('Price', '?')}")
            pkg = next((w for w in re.split(r"[\s,]+", p.get("Description", "")) if w in METRIC), "")
            out.append("      " + add_line(p["LCSC"], p.get("Part", ""), p.get("Description", ""), pkg, p["symbol"],
                                           p.get("Footprint")))
        out.append("Paste the s.add(...) line (set X, Y and the reference); always pass footprint= and fields=.")
    if a.get("online") or len(hits) < 3:
        res, error = online(q, limit)
        if error:
            out.append(f"Online search failed ({error}).")
        elif res:
            known = {p["LCSC"] for p in library()}
            out.append("JLC catalogue (jlcsearch.tscircuit.com, live stock). Extended parts cost a setup fee per "
                       "unique part:")
            for c in res:
                code = f"C{c['lcsc']}"
                cls = "Basic/Pref" if code in known else ("Preferred" if c.get("is_preferred") else
                                                          ("Basic" if c.get("is_basic") else "Extended"))
                stock = c.get("stock")
                out.append(f"  {code}  {cls:<9}  {c['mfr']}  {c['package']}  stock {stock if stock is not None else '?'}"
                           f"  {price1(c.get('price'))}  {c.get('description', '')[:80]}")
                out.append("      " + add_line(code, c["mfr"], c.get("description", "") + (
                    " capacitor" if c.get("capacitance_farads") else " resistor" if c.get("resistance") else ""),
                    c["package"]))
        elif not hits:
            out.append("No parts found. Try fewer or different words (e.g. '10pF 0402' instead of '10pF C0G 0402').")
    print("\n".join(out))


if __name__ == "__main__":
    try:
        main(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})
    except ValueError:
        print("Error: the argument must be a JSON object")
