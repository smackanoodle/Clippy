#!/usr/bin/env python3
"""PDF tools for Clippy Daemon's research skill: find, read, figures, show.

Stdlib + poppler (pdftotext, pdfinfo). Each command takes one JSON argument, e.g.
    pdf_tool.py find '{"query": "dropout voltage", "folder": "~/Documents/Datasheets"}'
Output is kept under ~5000 characters so it fits a small model's context.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
LIMIT = 5000
CACHE = Path(f"/var/tmp/clippy-pdf-cache-{os.getuid()}")  # private tmpfs inside the sandbox, so nothing to review
CAPTION = re.compile(r"^\s*(Figure|Fig\.|Graph|Table)\s*([A-Z]?\d+(?:[-.‑–]\d+)*[a-z]?)\s*[.:\-–—]?\s+(\S.*)$", re.I)


def default_dir():
    try:
        cfg = json.loads((HOME / ".config/clippy/settings.json").read_text())
        return os.path.expanduser(cfg.get("daemon_pdf_dir") or "~/Documents/Datasheets")
    except (OSError, ValueError):
        return os.path.expanduser("~/Documents/Datasheets")


def fail(msg):
    print("Error: " + msg)
    sys.exit(1)


def resolve(p, must_exist=True):
    p = Path(os.path.expanduser(str(p)))
    if not p.is_absolute():
        p = Path.cwd() / p
    if must_exist and not p.exists():
        # a bare name: look for it in the datasheet folder
        alt = Path(default_dir()) / p.name
        if alt.exists():
            return alt
        fail(f"{p} not found")
    return p


def pdfs_in(folder):
    folder = resolve(folder)
    if folder.is_file():
        return [folder]
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        out += [Path(root) / f for f in files if f.lower().endswith(".pdf")]
        if len(out) > 400:
            break
    return sorted(out)


def pages_of(pdf, layout=False):
    """The PDF's text as a list of pages (cached by path, size and mtime)."""
    if not shutil.which("pdftotext"):
        fail("pdftotext is missing: sudo dnf install poppler-utils")
    st = pdf.stat()
    key = hashlib.sha1(f"{pdf}|{st.st_size}|{st.st_mtime}|{layout}".encode()).hexdigest()
    f = CACHE / (key + ".txt")
    try:
        text = f.read_text()
    except OSError:
        cmd = ["pdftotext", "-enc", "UTF-8"] + (["-layout"] if layout else []) + [str(pdf), "-"]
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=120)
        text = r.stdout
        try:
            CACHE.mkdir(mode=0o700, exist_ok=True)
            f.write_text(text)
        except OSError:
            pass
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def terms(query):
    return [t for t in re.findall(r'"[^"]+"|\S+', query.lower()) if len(t.strip('"')) > 1]


def score(text, ts):
    low = text.lower()
    return sum(low.count(t.strip('"')) for t in ts), all(t.strip('"') in low for t in ts)


def page_rank(page, ts):
    """How likely this page is THE place for the query: headings count most; contents/revision pages least."""
    s, every = score(page, ts)
    low = page.lower()
    if not s or any(t.startswith('"') and t.strip('"') not in low for t in ts):  # "quoted" = must be there
        return 0
    lines = page.splitlines()
    heads = sum(1 for l in lines if score(l, ts)[1] and len(l.strip()) < 2 * len(" ".join(ts)) + 14
                and "..." not in l)
    leaders = sum(1 for l in lines if re.search(r"\.{6,}", l))
    s = (s + 8 * heads) * (2 if every else 1)
    return s / 6 if leaders > 5 else s


def short(p):
    try:
        return "~/" + str(p.relative_to(HOME))
    except ValueError:
        return str(p)


def clip_out(lines):
    out, n = [], 0
    for l in lines:
        if n + len(l) > LIMIT:
            out.append(f"... (more; narrow the query)")
            break
        out.append(l)
        n += len(l) + 1
    print("\n".join(out))


def captions(pages):
    """[(page, kind, number, caption)] for every Figure/Table caption."""
    found, seen = [], set()
    for i, page in enumerate(pages, 1):
        lines = page.splitlines()
        for j, line in enumerate(lines):
            m = CAPTION.match(line)
            if not m:
                continue
            cap = m.group(3).strip()
            if cap.count("(") > cap.count(")") and j + 1 < len(lines):
                cap += " " + lines[j + 1].strip()  # caption wrapped onto the next line
            if len(cap) < 3 or re.match(r"^\d", cap):  # "Figure 3 shows..." in body text is not a caption
                continue
            kind = "table" if m.group(1).lower() == "table" else "figure"
            k = (kind, m.group(2), i)
            if k in seen:
                continue
            seen.add(k)
            found.append((i, kind, m.group(2), cap))
    return found


def cmd_find(a):
    query = str(a.get("query") or "").strip()
    if not query:
        fail("give a query")
    ts = terms(query)
    files = pdfs_in(a.get("folder") or a.get("file") or default_dir())
    if not files:
        fail(f"no PDFs in {a.get('folder') or default_dir()}")
    hits = []
    for pdf in files:
        name_hit = all(t.strip('"') in pdf.name.lower() for t in ts)
        try:
            pages = pages_of(pdf)
        except Exception as e:
            hits.append((0, short(pdf), 0, f"(could not read: {e})"))
            continue
        for i, page in enumerate(pages, 1):
            s = page_rank(page, ts)
            if not s:
                continue
            every = True
            best = max(page.splitlines() or [""], key=lambda l: score(l, ts)[0])
            hits.append((s + (5 if name_hit else 0), short(pdf), i, best.strip()[:160]))
        if name_hit and not any(h[1] == short(pdf) for h in hits):
            hits.append((5, short(pdf), 1, f"(file name matches; {len(pages)} pages)"))
    hits.sort(key=lambda h: -h[0])
    if not hits:
        print(f"No matches for '{query}' in {len(files)} PDF(s). Try fewer or different words.")
        return
    lim = max(1, min(int(a.get("limit") or 15), 40))
    lines = [f"{len(hits)} matching pages in {len(files)} PDF(s); best first (file | page | line):"]
    lines += [f"{f} | p{p} | {t}" for _, f, p, t in hits[:lim]]
    clip_out(lines)


def parse_pages(spec, n):
    out = []
    for part in str(spec).replace(" ", "").split(","):
        if not part:
            continue
        a, _, b = part.partition("-")
        lo, hi = int(a), int(b or a)
        out += range(max(1, lo), min(n, hi) + 1)
    return out


def cmd_read(a):
    pdf = resolve(a.get("file") or fail("give a file"))
    layout = a.get("layout", True)  # keeps table columns lined up
    pages = pages_of(pdf, layout=bool(layout))
    q = str(a.get("query") or "").strip()
    if a.get("pages"):
        want = parse_pages(a["pages"], len(pages))
    elif q:
        ts = terms(q)
        ranked = sorted(range(len(pages)), key=lambda i: -page_rank(pages[i], ts))
        want = [i + 1 for i in ranked[:2] if page_rank(pages[i], ts)]
        if not want:
            fail(f"'{q}' isn't in {pdf.name}; try pdf_find with other words")
    else:
        want = [1]
    lines = [f"{short(pdf)} ({len(pages)} pages)"]
    for p in want:
        text = re.sub(r"[ \t]+\n", "\n", pages[p - 1])
        if layout:  # shrink the wide padding of layout mode (~3x fewer tokens), keeping columns roughly aligned
            text = re.sub(r" {3,}", lambda m: " " * max(2, len(m.group()) // 4), text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        if q and not a.get("pages"):  # only the part of the page around the match
            ts, lines_ = terms(q), text.splitlines(keepends=True)
            head = next((i for i, l in enumerate(lines_) if score(l, ts)[1] and len(l.strip()) < 60), None)
            if head is not None:
                at = max(0, sum(len(l) for l in lines_[:head]) - 100)
            else:
                at = max(0, text.lower().find(ts[0].strip('"')) - 1200)
            text = ("..." if at else "") + text[at:at + 3000]
        lines.append(f"--- page {p} ---")
        lines += text.splitlines()
    caps = [c for c in captions(pages) if c[0] in want and c[1] == "figure"]
    if caps:
        lines.append("--- graphs/figures on these pages (images: you cannot read them; use pdf_show) ---")
        lines += [f"p{p} Figure {n}: {c}" for p, _, n, c in caps]
    clip_out(lines)


def cmd_figures(a):
    pdf = resolve(a.get("file") or fail("give a file"))
    pages = pages_of(pdf)
    kind = str(a.get("kind") or "figure").lower()
    caps = [c for c in captions(pages) if kind == "all" or c[1] == kind.rstrip("s")]
    q = str(a.get("query") or "").strip()
    if q:
        ts = terms(q)
        caps = sorted([c for c in caps if score(c[3], ts)[0]], key=lambda c: -score(c[3], ts)[0])
    if not caps:
        print(f"No {kind} captions{' matching ' + repr(q) if q else ''} in {pdf.name}. "
              "Use pdf_find to search the text instead.")
        return
    lines = [f"{short(pdf)}: {len(caps)} {kind}{'s' if kind != 'all' else ''} (page | number | caption):"]
    lines += [f"p{p} | {k.title()} {n} | {c}" for p, k, n, c in caps]
    clip_out(lines)


def viewer_cmd(pdf, page, find):
    if shutil.which("okular"):
        return ["okular", "-p", str(page)] + (["--find", find] if find else []) + [str(pdf)]
    if shutil.which("evince"):
        return ["evince", f"--page-index={page}"] + ([f"--find={find}"] if find else []) + [str(pdf)]
    if shutil.which("zathura"):
        return ["zathura", "-P", str(page), str(pdf)]
    return ["xdg-open", str(pdf)]


def cmd_show(a):
    pdf = resolve(a.get("file") or fail("give a file"))
    upper = os.environ.get("CLIPPY_SANDBOX_UPPER")  # a PDF downloaded inside the sandbox lives in its layer
    if upper:
        try:
            alt = Path(upper) / pdf.relative_to(HOME)
            if alt.exists():
                pdf = alt
        except ValueError:
            pass
    page, find, what = a.get("page"), None, ""
    fig = str(a.get("figure") or "").strip()
    if fig:
        pages = pages_of(pdf)
        caps = captions(pages)
        num = re.sub(r"^(figure|fig\.?|table)\s*", "", fig, flags=re.I).strip().rstrip(".")
        exact = [c for c in caps if c[2] == num]
        if exact:
            best = exact
        else:
            ts = terms(fig)
            best = sorted([c for c in caps if score(c[3], ts)[0]], key=lambda c: -score(c[3], ts)[0])
        if not best:
            fail(f"no figure matching '{fig}'. Call pdf_figures to list them.")
        p, kind, n, cap = best[0]
        page, what = p, f"{kind.title()} {n}: {cap}"
        find = f"{'Table' if kind == 'table' else 'Figure'} {n}"
        others = [f"p{c[0]} {c[1].title()} {c[2]}: {c[3]}" for c in best[1:4] if c[2] != n]
    else:
        others = []
    page = int(page or 1)
    cmd = viewer_cmd(pdf, page, find)
    env = dict(os.environ)
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, env=env)
    except OSError as e:
        fail(f"could not start {cmd[0]}: {e}")
    print(f"Opened {short(pdf)} at page {page} in {cmd[0]}" + (f", highlighting {what}" if what else "") + ".")
    if others:
        print("Other close matches: " + "; ".join(others))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("find", "read", "figures", "show"):
        fail("usage: pdf_tool.py find|read|figures|show '{json}'")
    try:
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    except ValueError as e:
        fail(f"bad JSON argument: {e}")
    try:
        globals()["cmd_" + sys.argv[1]](args)
    except subprocess.TimeoutExpired:
        fail("pdftotext took too long on that file")
    except (ValueError, OSError) as e:
        fail(str(e))


if __name__ == "__main__":
    main()
