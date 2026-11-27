# Changelog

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
