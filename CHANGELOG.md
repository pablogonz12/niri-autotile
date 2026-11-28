# Changelog

## Unreleased
- Games launched from Steam are left alone whatever their app id (native Linux
  games, Proton and Wine `.exe` windows), detected from Steam's `SteamGameId`
  in the game's environment. X11 windows are resolved to their real pid through
  a small built-in X11 query, since xwayland-satellite owns them in niri's IPC.
  `skip_steam_games = false` turns it off.
- View alignment never touches a skipped workspace.

## v4.2
- Keybind commands start about 3× faster (≈55 ms → ≈15 ms): no argparse on the
  common command lines, lazy imports, and `make install` now installs a
  byte-compiled module behind a small launcher.
- The view realigns as soon as clients take their new width (a few ms after
  their commit instead of up to ~40 ms later), so the scroll-back is shorter.
- The daemon no longer wakes every 0.5 s while idle; SIGHUP reload wakes it.

## v4.1
- Fixed: opening the third or fourth window could leave the strip hanging off
  one edge with empty space at the other, because niri keeps its scroll
  position when the new column shrinks. The view now snaps back to whole
  columns (`align_view`, on by default).
- Expelling a window into its own column (Mod+Period) sizes it like a new one,
  including when the screen is already full.

## v4
- Modules (`[modules]`): autofill (on), focus and scratchpad (opt-in).
- One layout owner per workspace (`[workspaces."name"] layout = "autofill" | "none"`).
- `focus-last` (Alt+Tab between the two most recent windows) and
  `focus-or-spawn` (focus an app if it's open, else launch it).
- Scratchpads: summon/hide floating windows on a holding workspace; stateless,
  so a daemon restart never strands a window (`scratchpad list`, `show-all`).
- `manual_resize = "never-touch"`: a column you resize yourself is left alone
  until it closes; the remaining columns share what's left.
- Rebuilds its state from a fresh snapshot after an IPC reconnect.
- `retile --all`, readable connection errors, `--help` for every command.
- Auto-tabs are deferred: grouping needs several focus-dependent actions that
  niri can't apply atomically.

## v3
Generic regex rules, output overrides, persistent IPC reconnect, config reload,
workspace pause, inspection commands, integration tests and packaging.

## v2
Persistent IPC, fast event coalescing, layout retry and consume/expel detection.

## v1
Initial auto-fill daemon using `niri msg` subprocesses.
