# Clippy

A local AI assistant for the Linux desktop (built on Fedora KDE), running entirely on your own machine through [llama.cpp](https://github.com/ggml-org/llama.cpp)'s `llama-server`, which Clippy starts and manages itself. It has two parts:

- **Clippy** (`clippy.py`): a paperclip that lives in the system tray. Ask it to dim the screen, pause the music, find a file, or tell you what's eating your RAM. It always asks before acting.
- **Clippy Daemon** (`clippy_daemon.py`): a terminal agent for command-line work. It runs shell commands, edits files, uses Agent Skills and MCP servers, and can do everything in a copy-on-write **sandbox** first so you can review the changes before they touch your real system.

Both are single Python files designed for **small local models** (tested with a 4B model on CPU with a small context window). They keep prompts and tool lists short so the model stays fast and on task.

> Not affiliated with or endorsed by Microsoft. The paperclip is drawn in code.

---

## Clippy (tray assistant)

- Lives in the tray and drops down a chat panel.
- **Two-stage tools:** keywords (or a quick router call) choose which tools the model sees, so the prompt stays small.
- **Built-in tools:** brightness, volume, media controls, Wi-Fi, Bluetooth, power profile, lock screen, open apps / URLs / System Settings pages, system info, a live system monitor, screenshots, timers, file search, text search, folder trees, reading files and listing the Trash.
- **Every action asks first.** You can let specific harmless tools (volume, brightness...) run without asking.
- Credential folders (`~/.ssh`, `~/.gnupg`, browser profiles, keyrings...) are off limits to file tools.
- A settings dialog for the model, server, context length, temperature, approvals and Clippy Daemon.
- The **`>_` button** opens Clippy Daemon in a terminal, unloading Clippy's model first only when the daemon is set to a different model (the same model stays loaded and is reused).

Adding a tool means writing a function and putting a `@reg(...)` line above it.

## Clippy Daemon (terminal agent)

```sh
python3 clippy_daemon.py                       # interactive session
python3 clippy_daemon.py -p "task"             # one-shot (scripts/cron); add --yes to skip approvals
git diff | python3 clippy_daemon.py -p "write a commit message for this"
```

- **Tools:** `bash`, `read`, `write`, `edit`, `glob`, `grep`, `web_search`, `web_fetch`, plus any **MCP servers** from standard `mcp.json` files (stdio or HTTP).
- **Skills:** standard [Agent Skills](https://agentskills.io) folders (`<name>/SKILL.md`), the same format used by OpenClaw, Claude Code and LM Studio. It looks in `./.agents/skills`, `~/.config/clippy/skills`, `~/.agents/skills`, `~/.openclaw/skills` and `~/.lmstudio/skills`, plus the `skills/` folder that ships with Clippy.
- **Listed, hidden or off:** every skill is *listed* (named in each prompt), *hidden* (costs nothing in the prompt, but loadable by exact name, e.g. when another skill points to it) or *off*. Set this in Clippy → Settings → Daemon Skills, with `/skills hide|show|off|reset NAME`, or with the `daemon_skills_hidden` pattern (default `kicad-*`). Skill folders and these settings are rescanned at every request, so new skills appear without a restart.
- **Skill tools:** a skill can include a `tools.json`. Its tools are only offered to the model after it loads that skill, so they cost no prompt space until they're needed. Each tool runs a command with its arguments as one JSON argument; `readOnly` tools run without asking, and the rest follow the approval mode and the sandbox like `bash`. A `readOnly` tool with `"host": true` runs outside the sandbox (for tools that open a window for you); it gets `$CLIPPY_SANDBOX_UPPER` to find files that only exist in the sandbox.
- **`AGENTS.md` / `CLAUDE.md`** in the working folder are added to the instructions.
- **Approvals:** `ask`, `auto-edit` or `yolo`. At any prompt you can also type feedback instead of yes/no.
- Live status line with timers, tokens/s and a context-usage bar. The conversation is compacted automatically when it gets long.

### Web and datasheets (research skill)

`web_search` and `web_fetch` are always available and run without asking. Search uses DuckDuckGo and falls back to Bing when DuckDuckGo rate-limits; set `daemon_search_url` (Settings → Clippy Daemon → Web search server) to use a SearXNG server instead. `web_fetch` returns a page's readable text in parts (`start`), or only the lines and links that mention something (`find`). A PDF link is downloaded into the PDF folder (`daemon_pdf_dir`, default `~/Documents/Datasheets`).

The bundled **`research`** skill adds four read-only PDF tools that need poppler (`pdftotext`):

- `pdf_find`: searches every PDF in a folder (your datasheet folder, or any folder you name in the request) and returns file, page and matching line.
- `pdf_read`: the text of the pages you name, or of the best page for a heading like "Electrical Characteristics". Tables keep their columns.
- `pdf_figures`: lists graphs and tables with page and caption ("p11 | Figure 6-14 | Ripple Rejection vs Frequency").
- `pdf_show`: opens the PDF on your screen at that figure, with its caption highlighted (Okular, else Evince, zathura or `xdg-open`).

A text-only local model can't read graphs, so the skill tells it to open them for you with `pdf_show` and never to make up values from a curve.

### Electronics and KiCad

The bundled **`circuit-design`** skill is the starting point for circuit work: it checks a requested circuit for things that would break (an LED with no resistor, shorts, overvoltage) before building it, carries short reference notes from Ohm's law up to PCB layout and signal integrity, and adds three read-only tools (`kicad_overview`, `kicad_check`, `kicad_nets`). It needs KiCad 8+ (`kicad-cli`).

It also has tools for **JLCPCB parts** (`jlc_parts`: JLC's Basic/Preferred parts from the [JLCPCB KiCad Library](https://github.com/CDFER/JLCPCB-Kicad-Library) offline, plus the live catalogue through [jlcsearch](https://jlcsearch.tscircuit.com)) and **NFC coil antennas** (`nfc_coil`: computes the turns and tuning capacitor for a tag chip and writes a KiCad footprint). Tested example scripts in `skills/circuit-design/examples/` build complete boards: a 5V LED board and a phone-writable NFC tag (ST25DV04KC), both clean on ERC, DRC and JLC's limits.

To install the JLCPCB library where KiCad and the tool expect it (or use KiCad's Plugin and Content Manager), unzip a [release](https://github.com/CDFER/JLCPCB-Kicad-Library/releases) so that `symbols/`, `footprints/` and `3dmodels/` land in `~/.local/share/kicad/10.0/3rdparty/<folder>/com_github_CDFER_JLCPCB-Kicad-Library`, add the libraries to KiCad's symbol and footprint tables as `PCM_JLCPCB-*` / `PCM_JLCPCB`, and set `KICAD8_3RD_PARTY` to `~/.local/share/kicad/10.0/3rdparty` (its 3D models use that variable).

For drawing schematics, routing boards and fab exports it hands off to [roccoagain/kicad-agent-skills](https://github.com/roccoagain/kicad-agent-skills) (MIT, KiCad 10), installed separately:

```sh
git clone --depth 1 https://github.com/roccoagain/kicad-agent-skills.git /tmp/kas
mkdir -p ~/.agents/skills && cp -r /tmp/kas/skills/* ~/.agents/skills/
sudo dnf install -y kicad poppler-utils librsvg2-tools ngspice   # Fedora
```

### Sandbox mode

Start with `--sandbox` (or turn it on in settings). Tools then run inside [bubblewrap](https://github.com/containers/bubblewrap):

- Your home folder is a **copy-on-write overlay**, so nothing real changes.
- System folders are read-only, credential folders are hidden and `sudo` is blocked.
- Every action is recorded.

Then:

| Command | What it does |
|---|---|
| `/review` | Shows changed files (with diffs) and the recorded actions |
| `/apply` | Replays the recorded actions on the real system one at a time, then checks that the result matches the sandbox |
| `/apply files` | Copies the sandbox's resulting files over instead (deletions go to the Trash) |
| `/discard` | Throws the sandbox away |

At each step of `/apply` you can **`[e]dit`** the step before it runs (rename a file, change a title, move it to another folder). You can also **`[r]eplace`** a piece of text, such as a project name, in that step and every step after it. Edits never touch the sandbox's own record.

### Notifications

`/notify` sets a script to run whenever a request finishes, which is handy for long jobs. It can write a starter script that shows a KDE notification and plays a sound. The script receives `CLIPPY_STATUS`, `CLIPPY_REPLY`, `CLIPPY_PROMPT`, `CLIPPY_SECONDS` and more as environment variables.

### Commands

```
/help  /tools  /skills [hide|show|off|reset NAME]  /mcp  /skill NAME  /mode ask|auto-edit|yolo  /cd PATH  /reset
/thinking  /review  /apply [files]  /discard  /notify [PATH|test|off]  /exit
!COMMAND   run a shell command yourself; its output is shared with the model
```

---

## Install

You need **Linux with KDE Plasma** (other desktops mostly work too), **Python 3.10+**, **llama.cpp's `llama-server`** and a model with tool-calling support in GGUF format.

- **llama-server:** download a CPU build from the [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) (`llama-bNNNN-bin-ubuntu-x64.tar.gz`; it runs on Fedora too) and put `llama-server` on your PATH, for example in `~/.local/bin`. Use a recent build, because prompt caching for hybrid models such as LFM2.5 was fixed in 2026.
- **Models:** Clippy uses every `.gguf` file in `~/.lmstudio/models` and `~/.local/share/clippy/models`, so models you downloaded with LM Studio keep working. Download more from Hugging Face into either folder. Tested with LFM2.5-8B-A1B and Qwen3-30B-A3B.

```sh
sudo dnf install -y python3-pyqt6 brightnessctl playerctl ripgrep bubblewrap   # Fedora
git clone https://github.com/smackanoodle/Clippy.git
cd Clippy
./install.sh        # checks dependencies, installs the daemon sprite, adds Clippy to autostart
python3 clippy.py &
```

Clippy starts `llama-server` on `127.0.0.1:8080` the first time it needs a model, and leaves it running. The server loads and unloads models on request, one at a time by default. The details are in `llm_server.py`.

`./install.sh --no-autostart` skips the login entry, and `./install.sh --uninstall` removes it. Keep `clippy.py` and `clippy_daemon.py` in the same folder, because Clippy finds the daemon next to itself.

## Configuration

Everything lives in `~/.config/clippy/`:

| File | Purpose |
|---|---|
| `settings.json` | All settings. Clippy's are top-level keys and the daemon's are `daemon_*`. Edit them in Clippy → Settings. |
| `skills/` | Your Agent Skills |
| `mcp.json` | MCP servers: `{"mcpServers": {"name": {"command": "...", "args": [...]}}}` |
| `clippy_daemon.png` | The daemon's pixel-art mascot (edit freely) |
| `notify.sh` / `notify.log` | The `/notify` script and its output |
| `llama-models.ini` | The model list `llama-server` reads, written from your model files: context length, threads and sampling per model. Rewritten automatically; set `llm_*` keys in `settings.json` instead. |
| `llama-api-key` | The local server's API key, so web pages in your browser can't use it |
| `sessions/` | A log of each Clippy Daemon session (the newest 30), for finding out what went wrong |

Model server settings in `settings.json`:
- `llm_models_dirs`: folders to scan for models
- `llm_threads`: CPU threads (0 = physical cores)
- `llm_max_models`: models loaded at once
- `llm_ctx`: the default context length
- `llm_idle_minutes`: unload models after this long idle
- `llm_model_args`: extra `llama-server` flags per model, such as `{"qwen3-30b-a3b": {"ctx-size": 8192}}`

Set `llm_server` to `false` to use a server you run yourself at `base`. The server's log is `~/.cache/clippy/llama-server.log`.

The sandbox's data lives in `/var/tmp/clippy-sandbox-$UID`. It has to be outside `$HOME` because overlayfs won't stack a folder on top of itself.

## Credits

- **Idea, design and refinement:** [@smackanoodle](https://github.com/smackanoodle). They came up with the project, decided how it should behave and look, tested it on real hardware, and shaped it through many rounds of feedback into something actually usable day to day.
- **Code:** written by **Claude** (Anthropic's AI model) in [Claude Code](https://claude.com/claude-code), based on that direction.

## License

[GPL-3.0](LICENSE)
