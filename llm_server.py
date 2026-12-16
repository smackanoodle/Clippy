"""Local model server for Clippy and Clippy Daemon: llama.cpp's llama-server in router mode.

One llama-server process (the router) serves every downloaded GGUF model under its own name and starts a child
process per loaded model, so models load and unload on request, like LM Studio. Compared with LM Studio's
bundled runtime it is newer (prompt-cache fixes for hybrid models such as LFM2.5: on the T480 a follow-up tool
call re-reads ~30 tokens instead of ~510) and every flag is under our control.

  Server:   http://127.0.0.1:8080/v1 (OpenAI-compatible; /v1/messages is Anthropic-compatible, for Claude Code)
  Models:   every .gguf under llm_models_dirs (default ~/.lmstudio/models:~/.local/share/clippy/models)
  Presets:  ~/.config/clippy/llama-models.ini, written from those files and the settings below (edit the settings,
            not the file: it is rewritten). Extra flags per model: "llm_model_args" in settings.json, e.g.
            {"qwen3-30b-a3b": {"ctx-size": 8192}}
  API key:  ~/.config/clippy/llama-api-key (the server would otherwise accept requests from any web page)
  Log:      ~/.cache/clippy/llama-server.log

Install llama-server: download a CPU build from https://github.com/ggml-org/llama.cpp/releases (for example
llama-bNNNN-bin-ubuntu-x64.tar.gz), unpack it and put llama-server on PATH (or ~/.local/bin).
"""
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
CONF = HOME / ".config" / "clippy"
PRESETS = CONF / "llama-models.ini"
KEYFILE = CONF / "llama-api-key"
CACHE = HOME / ".cache" / "clippy"
LOG = CACHE / "llama-server.log"
PIDFILE = CACHE / "llama-server.pid"
DEFAULT_BASE = "http://127.0.0.1:8080/v1"
OLD_BASES = {"http://127.0.0.1:1234/v1", "http://localhost:1234/v1", "http://127.0.0.1:1234", "http://localhost:1234"}

SERVER_DEFAULTS = {
    "llm_server": True,          # start and manage llama-server (off: use "base" as is, e.g. a server you run)
    "llm_models_dirs": "~/.lmstudio/models:~/.local/share/clippy/models",
    "llm_threads": 0,            # 0 = physical cores (more threads than cores was slower on the T480)
    "llm_max_models": 1,         # models loaded at once; loading another unloads the least recently used
    "llm_ctx": 8192,             # context for models no setting asks more of
    "llm_idle_minutes": 0,       # unload models after this long idle (0 = keep them loaded)
    "llm_model_args": {},        # extra llama-server flags per model name
}

# Sampling the model makers recommend; a request's own temperature etc. still wins.
FAMILY_ARGS = [
    # Liquid AI model card. LFM2 is a hybrid (conv + attention) model: its cache can only resume from checkpoints
    # saved between processing batches, so small batches let a new request reuse all but its last ~64 tokens
    # (T480: 1.7 s instead of 8.3 s for a Clippy request with the same tools; a cold prompt is ~10% slower).
    (re.compile(r"lfm2", re.I), {"temp": 0.2, "top-k": 80, "repeat-penalty": 1.05, "ubatch-size": 64}),
    (re.compile(r"qwen3", re.I), {"temp": 0.6, "top-p": 0.95, "top-k": 20, "min-p": 0}),      # Qwen3 thinking mode
]
SKIP = re.compile(r"mmproj|embed|reranker|vocab", re.I)
QUANT = re.compile(r"([.-](i?q\d[\w]*|f16|bf16|f32|fp16))+$", re.I)
SPLIT = re.compile(r"-0*(\d+)-of-0*\d+$", re.I)


class ServerError(RuntimeError):
    pass


# ------------------------------------------------------------------ settings
def settings():
    """Server settings from ~/.config/clippy/settings.json, over the defaults above."""
    try:
        saved = json.loads((CONF / "settings.json").read_text())
    except (OSError, ValueError):
        saved = {}
    return {**SERVER_DEFAULTS, **{k: v for k, v in saved.items() if k in SERVER_DEFAULTS}}


def migrate(cfg):
    """Point settings saved for LM Studio at this server: its URL, and its model names (qwen/qwen3-30b-a3b ->
    qwen3-30b-a3b). Changes cfg in place; returns True if anything changed."""
    changed = False
    if cfg.get("base", "").strip().rstrip("/") in OLD_BASES:
        cfg["base"], changed = DEFAULT_BASE, True
    if str(cfg.get("daemon_base", "")).strip().rstrip("/") in OLD_BASES:
        cfg["daemon_base"], changed = "", True
    names = None
    for key in ("model", "daemon_model"):
        old = str(cfg.get(key) or "").strip()
        if old:
            names = names if names is not None else list(scan_models())
            new = resolve(old, names)
            if new and new != old:
                cfg[key], changed = new, True
    return changed


def base(cfg=None):
    return ((cfg or {}).get("base") or DEFAULT_BASE).strip().rstrip("/")


def is_local(url):
    return bool(re.match(r"https?://(127\.0\.0\.1|localhost)(:|/|$)", url or ""))


# ------------------------------------------------------------------ models on disk
def model_dirs():
    return [Path(os.path.expanduser(d)) for d in str(settings()["llm_models_dirs"]).split(":") if d.strip()]


def model_name(path):
    """Short name for a GGUF file: Huihui-LFM2.5-8B-A1B-abliterated.Q4_K_M.gguf -> huihui-lfm2.5-8b-a1b-abliterated."""
    stem = SPLIT.sub("", Path(path).stem)
    return QUANT.sub("", stem).lower() or stem.lower()


def scan_models():
    """{name: path} of every chat model file (vision projectors, embedding models and split parts skipped)."""
    found = {}
    for root in model_dirs():
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.gguf")):
            if SKIP.search(p.name):
                continue
            m = SPLIT.search(p.stem)
            if m and int(m.group(1)) != 1:
                continue
            name = model_name(p)
            if name in found and found[name] != p:  # two quants of one model: keep both, the second by file name
                name = SPLIT.sub("", p.stem).lower()
            found.setdefault(name, p)
    return found


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", QUANT.sub("", s.lower().split("/")[-1]))


def resolve(name, names=None):
    """The model name this server uses for `name` (exact, or an LM Studio-style name such as
    qwen/qwen3-30b-a3b or a file path), or "" if no downloaded model matches."""
    names = list(names if names is not None else scan_models())
    name = (name or "").strip()
    if name in names:
        return name
    want = _norm(Path(name).stem if name.endswith(".gguf") else name)
    exact = [n for n in names if _norm(n) == want]
    if exact:
        return exact[0]
    close = [n for n in names if want and (want in _norm(n) or _norm(n) in want)]
    return close[0] if len(close) == 1 else ""


# ------------------------------------------------------------------ presets
def threads():
    n = int(settings()["llm_threads"] or 0)
    if n > 0:
        return n
    try:  # physical cores: unique (physical id, core id) pairs
        cores, cur = set(), {}
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            if k in ("physical id", "core id"):
                cur[k] = v
            elif not k and cur:
                cores.add((cur.get("physical id"), cur.get("core id")))
                cur = {}
        if cur:
            cores.add((cur.get("physical id"), cur.get("core id")))
        return max(1, len(cores))
    except OSError:
        return max(1, (os.cpu_count() or 2) // 2)


def preset_text(ctx_for=None):
    """The router's preset file: one section per downloaded model with its path, context and sampling."""
    s, asked = settings(), preset_ctxs()  # keep contexts asked for earlier (Clippy 8k, daemon 16k...)
    for k, v in (ctx_for or {}).items():
        asked[k] = max(int(v or 0), asked.get(k, 0))
    ctx_for = asked
    lines = ["# Written by Clippy (llm_server.py) from your model files and settings; edits here are overwritten.",
             "[*]", f"threads = {threads()}", "parallel = 1",  # one slot: every request reuses the same cache
             "ctx-checkpoints = 32", "checkpoint-min-step = 64", "cache-ram = 2048", ""]
    for name, path in sorted(scan_models().items()):
        args = {"model": str(path), "ctx-size": max(int(s["llm_ctx"]), int(ctx_for.get(name) or 0))}
        for rx, fam in FAMILY_ARGS:
            if rx.search(name):
                args.update(fam)
                break
        args.update((s["llm_model_args"] or {}).get(name, {}))
        lines += [f"[{name}]"] + [f"{k} = {v}" for k, v in args.items()] + [""]
    return "\n".join(lines)


def preset_ctxs():
    """{model: context length} from the current preset file."""
    out, section = {}, None
    try:
        for line in PRESETS.read_text().splitlines():
            line = line.strip()
            if line.startswith("["):
                section = line[1:-1]
            elif section and section != "*" and line.startswith("ctx-size"):
                out[section] = int(line.split("=", 1)[1])
    except (OSError, ValueError):
        pass
    return out


def preset_ctx(name):
    """Context length the current preset file gives `name` (0 if none)."""
    return preset_ctxs().get(name, 0)


def write_presets(ctx_for=None):
    """Write the preset file; True if it changed (the server must restart to see it)."""
    text = preset_text(ctx_for)
    try:
        if PRESETS.read_text() == text:
            return False
    except OSError:
        pass
    CONF.mkdir(parents=True, exist_ok=True)
    PRESETS.write_text(text)
    return True


# ------------------------------------------------------------------ server process
def api_key():
    try:
        key = KEYFILE.read_text().strip()
        if key:
            return key
    except OSError:
        pass
    CONF.mkdir(parents=True, exist_ok=True)
    key = "clippy-" + secrets.token_hex(16)
    fd = os.open(KEYFILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key + "\n")
    return key


def headers(url=None, json_body=True):
    """Request headers for the model server: the API key goes only to a local server."""
    h = {"Content-Type": "application/json"} if json_body else {}
    if url is None or is_local(url):
        h["Authorization"] = "Bearer " + api_key()
    return h


def binary():
    for p in (shutil.which("llama-server"), str(HOME / ".local" / "bin" / "llama-server")):
        if p and os.path.exists(p):
            return p
    return None


def _port(url):
    m = re.match(r"https?://[^/:]+:(\d+)", url)
    return int(m.group(1)) if m else 80


def _request(url, method="GET", body=None, timeout=10):
    req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                 headers(url), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"{}")


def root(url):
    """Server root from an API base (http://127.0.0.1:8080/v1 -> http://127.0.0.1:8080)."""
    url = url.rstrip("/")
    return url[:-3] if url.endswith("/v1") else url


def up(url=DEFAULT_BASE):
    try:
        with urllib.request.urlopen(root(url) + "/health", timeout=3) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def _our_pid():
    try:
        pid = int(PIDFILE.read_text())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


def start(url=DEFAULT_BASE, wait=30):
    """Start the router if nothing answers at url. Raises ServerError if it can't."""
    if up(url):
        return
    exe = binary()
    if not exe:
        raise ServerError("llama-server isn't installed. Get a CPU build from "
                          "https://github.com/ggml-org/llama.cpp/releases and put llama-server in ~/.local/bin.")
    if not scan_models():
        raise ServerError("No models found in " + ", ".join(map(str, model_dirs())) +
                          ". Download a .gguf model there (llm_models_dirs in settings.json sets the folders).")
    write_presets()
    s = settings()
    CACHE.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "--host", "127.0.0.1", "--port", str(_port(url)), "--models-preset", str(PRESETS),
           "--models-max", str(int(s["llm_max_models"]) or 1), "--api-key-file", str(KEYFILE),
           "--no-webui"]
    api_key()  # create the key file before the server reads it
    if int(s["llm_idle_minutes"] or 0) > 0:
        cmd += ["--sleep-idle-seconds", str(int(s["llm_idle_minutes"]) * 60)]
    with open(LOG, "ab") as log:
        log.write(f"\n=== {time.strftime('%F %T')} {' '.join(cmd)}\n".encode())
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             start_new_session=True)  # keeps running after Clippy exits, like LM Studio's server
    PIDFILE.write_text(str(p.pid))
    t0 = time.time()
    while time.time() - t0 < wait:
        if p.poll() is not None:
            raise ServerError(f"llama-server exited at start (code {p.returncode}); see {LOG}")
        if up(url):
            return
        time.sleep(0.3)
    raise ServerError(f"llama-server didn't answer within {wait} s; see {LOG}")


def stop(wait=20):
    """Stop the router this module started (its model processes stop with it)."""
    pid = _our_pid()
    if not pid:
        return False
    try:
        os.killpg(pid, signal.SIGTERM)
    except OSError:
        os.kill(pid, signal.SIGTERM)
    t0 = time.time()
    while time.time() - t0 < wait:
        try:
            os.kill(pid, 0)
        except OSError:
            break
        time.sleep(0.2)
    else:
        try:
            os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass
    PIDFILE.unlink(missing_ok=True)
    return True


def restart(url=DEFAULT_BASE):
    stop()
    t0 = time.time()
    while up(url) and time.time() - t0 < 10:
        time.sleep(0.2)
    start(url)


# ------------------------------------------------------------------ models on the server
def status(url=DEFAULT_BASE):
    """[(name, state)] for every model the server knows; state is loaded, loading, unloaded or failed."""
    data = _request(root(url) + "/models")["data"]
    return [(m["id"], (m.get("status") or {}).get("value", "loaded")) for m in data]


def loaded(url=DEFAULT_BASE):
    return [n for n, st in status(url) if st in ("loaded", "loading")]


def load(name, url=DEFAULT_BASE, wait=600, tick=None):
    """Load a model and wait until it is ready. tick(seconds) is called while waiting."""
    _request(root(url) + "/models/load", "POST", {"model": name}, timeout=30)
    t0 = time.time()
    while time.time() - t0 < wait:
        st = dict(status(url)).get(name)
        if st == "loaded":
            return
        if st in ("failed", "unloaded") and time.time() - t0 > 2:
            raise ServerError(f"{name} failed to load (out of memory? see {LOG})")
        if tick:
            tick(time.time() - t0)
        time.sleep(0.5)
    raise ServerError(f"{name} didn't finish loading within {wait} s")


def unload(name, url=DEFAULT_BASE):
    _request(root(url) + "/models/unload", "POST", {"model": name}, timeout=60)


def unload_all(url=DEFAULT_BASE, keep=None):
    gone = [n for n in loaded(url) if n != keep]
    for n in gone:
        unload(n, url)
    return gone


def ensure(name, ctx=0, url=None, tick=None, say=None):
    """Make `name` ready to answer with at least `ctx` tokens of context, starting the server if needed.
    Returns the server's name for the model. With "llm_server" off (or a non-local URL) only checks the name."""
    url = url or DEFAULT_BASE
    say = say or (lambda msg: None)
    if not settings()["llm_server"] or not is_local(url):
        return name
    names = scan_models()
    real = resolve(name, names) if name else ""
    if name and not real:
        raise ServerError(f"No downloaded model matches {name!r}. Models: {', '.join(sorted(names)) or 'none'}")
    if not real:
        real = (loaded(url) if up(url) else [None])[0] or sorted(names)[0]
    if ctx and preset_ctx(real) < ctx:
        # the context is fixed per model when the server starts: rewrite the presets and restart it
        write_presets({real: ctx})
        if up(url):
            say(f"Restarting the model server to give {real} a {ctx}-token context...")
            restart(url)
    start(url)
    if real not in loaded(url):
        say(f"Loading {real}...")
        load(real, url, tick=tick)
    return real
