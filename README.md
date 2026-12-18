<p align="center">
  <img src="assets/pacman-live.svg" alt="Pac-Man Arcade for T3 Code" width="100%" />
</p>

# t3code-pacman

A living **Pac-Man arcade theme** for [T3 Code](https://t3.codes) — deep black CRT canvas, electric blue double-line maze borders, warm phosphor highlights, arcade menu sidebar, and real simulated Pac-Man gameplay running behind your chat with **zero JavaScript**.

## Install

### macOS / Linux

```bash
curl -fsSL https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/install.sh | bash
```

### Windows (PowerShell)

```powershell
New-Item -ItemType Directory -Force "$HOME\.t3\userdata\themes" | Out-Null
Invoke-WebRequest -Uri "https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/pacman.json" -OutFile "$HOME\.t3\userdata\themes\pacman.json"
```

### Manual (UI)

Download [`pacman.json`](https://raw.githubusercontent.com/mmahdishokri/t3code-pacman/main/pacman.json) and import it in **T3 Code → Settings → Appearance → Add a theme**.

## Highlights

- **Real 3-minute simulated match (180s):** Baked into pure CSS + SVG SMIL — **233/233 pellets**, **4/4 Power Pellets**, frightened ghosts with blue/white warning flashes, escalating score popups (`200` / `400`), eyes racing back to the Ghost House, and bonus fruits. Pellets are eaten through a single mask that follows Pac-Man's route, so the whole backdrop fits in ~37K characters.
- **Zero illegal pass-throughs:** Verified across every tick (0 hostile collisions, 0 mid-tick edge swaps).
- **Arcade cabinet sidebar:** `1UP / HIGH SCORE` marquee, lives · `READY!` · fruit HUD, a ghost per thread (10 colours), and status sprites — chomping Pac-Man for *Working*, frightened ghost for *Waiting*, cherry for *Done*.
- **Agent activity as a maze:** finished tool groups are eaten pellets, the running one is a power pellet, thinking is a pair of ghost eyes, errors are Blinky, subagents are a ghost train with per-agent status (Pac-Man running, cherry completed, frightened ghost waiting), and the timeline minimap is a pellet column with Pac-Man at your scroll position.
- **Composer mood buddy:** the text box stays clean; a ghost stands next to it — sad while it's empty, happier and bigger the more lines you write (up to starry eyes).
- **Readable messages:** solid dark cards, warm off-white text, Persian (RTL) friendly line height and mirrored decorations, maze-framed code blocks and tables, pellet bullets.
- **Attract mode:** the empty new-thread page shows the character roll call, a coffee-break chase and `PRESS START`.
- Respects `prefers-reduced-motion`.

## Regenerate

```bash
python3 scripts/generate.py
```

Runs the simulator, verifies zero wall/ghost collisions, appends the UI details from `styles/sections.css`, checks the theme stays under T3's 100,000-character CSS limit, and regenerates `pacman.json` and `assets/pacman-live.svg`.
