# niri-autotile

**The Hyprland bits you miss, on niri's scrolling canvas. Opt-in, one module at a time.**

[niri](https://github.com/niri-wm/niri) never resizes your windows behind your
back. That's a big part of why people love it, and also why a second window opens
as a half-width column next to empty space. niri-autotile is a small daemon that
adds the Hyprland habits people miss, through niri's IPC only. It has no
compositor patches, and pausing it gives you plain niri back.

| Module | What you get | Default |
|---|---|---|
| **autofill** | 1 column fills the screen, 2 take halves, 3 take thirds, then the canvas scrolls like normal niri | on |
| **scratchpad** | Hyprland-style special workspace: one key summons a floating terminal (or anything), the same key hides it | off |
| **focus** | `focus-last` (Alt+Tab between your two latest windows) and `focus-or-spawn` (focus Firefox if it's open, else launch it) | off |

<!-- TODO: record docs/demo.gif (open 1-4 terminals, toggle a scratchpad) -->

It's a single Python file (3.11+) with no dependencies.

## Install

```sh
git clone https://github.com/pablogonz12/niri-autotile.git
cd niri-autotile
make install                      # ~/.local/bin launcher, ~/.local/lib module, user unit
systemctl --user daemon-reload
systemctl --user enable --now niri-autotile.service
```

`make install PREFIX=/usr/local` installs the binary elsewhere; the unit runs
`%h/.local/bin/niri-autotile`, so edit its `ExecStart` if you change the prefix.
`make uninstall` removes everything. Arch users can build the included
`PKGBUILD` with `makepkg -si`.

The service starts with your niri session and restarts if it crashes.

## Autofill

| Columns on the workspace | Result on a wide monitor |
|---|---|
| 1 | full width |
| 2 | halves |
| 3 | thirds |
| 4+ | the new column opens at a third, and the canvas scrolls as usual |

Monitors under 2400 logical px (e.g. a laptop at 1.25× scale) fill up to two
columns before scrolling. It respects how niri works:

- **Your resizes stay.** By default a manual resize lasts until the next window
  opens or closes on that workspace. With `manual_resize = "never-touch"`, a
  column you resized yourself is never touched again until it closes, and the
  other columns share what's left.
- **Stacked windows count as one column. Floating windows are ignored.**
- **Games and video players are left alone.** A workspace with a game launched
  from Steam (native, Proton or Wine), `gamescope`, mpv or VLC is never
  touched. Steam games are recognised by the `SteamGameId` Steam sets in their
  environment, whatever their app id is. For X11 windows the daemon asks the X
  server (xwayland-satellite) for the window's pid; no extra tools are needed.
- **The view stays put on whole columns.** niri scrolls to show a new window
  at its default width. Once autofill shrinks it, the strip could hang off one
  edge with empty space at the other. niri-autotile then scrolls back so whole
  columns fill the screen: with niri's `center-visible-columns` when every
  column is already visible, otherwise by briefly focusing the column at the
  edge and refocusing your window. Turn it off with `align_view = false`.
- **Stacking works too.** `consume-window-into-column` (Mod+Comma) and
  `expel-window-from-column` (Mod+Period) refill the screen like closing and
  opening a window.

Bind pause/resume and a manual retile:

```kdl
binds {
    Mod+Alt+A repeat=false hotkey-overlay-title="Auto-fill: pause / resume" { spawn "niri-autotile" "toggle"; }
    Mod+Alt+R hotkey-overlay-title="Auto-fill: retile now" { spawn "niri-autotile" "retile"; }
}
```

`toggle --workspace` pauses only the focused workspace. Pause flags live in
`$XDG_RUNTIME_DIR`, so they reset on logout.

### Per-app rules

Rules match `app_id` and optionally `title` (Python regexes, searched anywhere).
For each action, the first matching rule wins:

```toml
# A lone terminal on a very wide monitor stays readable instead of edge to edge.
[[rules]]
app_id = '^(foot|kitty|Alacritty)$'
alone_width = 0.6667
min_output_width = 3000

# Steam's chat windows stay a narrow side panel; other columns share the rest.
[[rules]]
app_id = '^steam$'
title = '(?i)^(?!.*(?:^steam$|settings|propert|install|update|login|error|download|news)).+'
width = 0.28

# Never touch a workspace that has this app on it.
[[rules]]
app_id = '^org\.kde\.krita$'
skip = true
```

### Per-monitor and per-workspace

```toml
[outputs."DP-1"]           # output name from `niri msg outputs`
max_columns = 4

[workspaces."notes"]       # named workspace, or its index
layout = "none"            # plain niri here; "autofill" elsewhere
```

## Scratchpad

Like Hyprland's special workspace. Add a holding workspace and a key to niri:

```kdl
workspace "scratchpad"

binds {
    Mod+Grave { spawn "niri-autotile" "scratchpad" "toggle" "term"; }
}
```

```toml
[modules]
scratchpad = true

[scratchpads.term]
app_id = '^foot$'          # and/or title = '...'
command = ["foot"]
width = 0.7                # share of the monitor, default 0.7
height = 0.7
```

The first press starts the app. After that the key summons the window to the
focused workspace (floating, centred, focused), or sends it back to the
`scratchpad` workspace if it's already showing. The scratchpad works from niri's
current state on every press, not from daemon memory, so a crash or restart
can't strand a window. `niri-autotile scratchpad list` shows them all and
`scratchpad show-all` brings every one back. If the holding workspace doesn't
exist, toggle floats and centres the window in place, and `check-config` warns
you about it.

## Focus

```toml
[modules]
focus = true
```

```kdl
binds {
    Alt+Tab { spawn "niri-autotile" "focus-last"; }
    Mod+B   { spawn "niri-autotile" "focus-or-spawn" "^firefox$" "--" "firefox"; }
}
```

`focus-last` uses niri's focus timestamps (niri 26.04+) and falls back to
niri's own `focus-window-previous`.

## Commands

| Command | Does |
|---|---|
| `niri-autotile` | run the daemon (`--verbose` logs resizes, `--dry-run` only prints them) |
| `toggle`, `pause`, `resume` | global pause; `toggle --workspace` for the focused one |
| `retile [--all]` | apply the plan now to the focused (or every) workspace, even when paused |
| `plan` | print what it would do on the focused workspace, change nothing |
| `status` | service and pause state |
| `check-config` | validate the config |
| `scratchpad toggle NAME`, `list`, `show-all` | scratchpads |
| `focus-last`, `focus-or-spawn REGEX -- CMD...` | focus helpers |

`systemctl --user reload niri-autotile` reloads the config. If the new config is
invalid, the old one stays active and the journal says why.

## Configuration

Copy [`config.example.toml`](config.example.toml) to
`~/.config/niri-autotile/config.toml`. Every key is optional, and unknown keys
or wrong types are errors, so a typo never silently does nothing.

| Key | Default | Meaning |
|---|---|---|
| `wide_output_width` | `2400` | Logical width from which a monitor counts as wide |
| `max_columns_wide` | `3` | Columns that fill a wide monitor before scrolling |
| `max_columns_narrow` | `2` | Same for narrow monitors |
| `skip_app_ids` | games, mpv, VLC | App-id prefixes whose workspace is never touched |
| `tolerance` | `0.03` | Columns within 3% of the target aren't resized |
| `debounce` | `0.004` | Seconds to coalesce a burst of events |
| `manual_resize` | `keep-until-change` | or `never-touch` (see Autofill) |
| `align_view` | `true` | Scroll back to whole columns after autofill changes widths |
| `skip_steam_games` | `true` | Leave workspaces with a Steam-launched game alone |
| `modules` | autofill on | `autofill`, `scratchpad`, `focus` |
| `scratchpad_workspace` | `"scratchpad"` | Holding workspace for hidden scratchpads (put it before any table) |
| `[scratchpads.NAME]` | none | `app_id`/`title`, `command`, `width`, `height` |
| `[outputs.NAME]` | none | `max_columns` for that monitor |
| `[workspaces.NAME]` | none | `layout = "autofill"` or `"none"` |
| `[[rules]]` | none | `app_id`, `title`, then `skip`, `alone_width` (+ `min_output_width`), `width` |

Shares are between 0 and 1. If fixed widths add up to the whole screen, the
columns fall back to equal shares.

## How it works

One persistent IPC connection sends requests and a second one reads niri's
event stream. Window open, close, move and float events are coalesced per
workspace for 4 ms. The daemon waits until niri has placed the new window, then
reads that workspace's windows and monitor and computes target shares with a
pure function (`plan()`). It sends `SetWindowWidth` only for columns that are
off by more than the tolerance. If the IPC connection drops, the daemon
reconnects and rebuilds its state from a fresh snapshot. If niri itself goes
away, it exits and systemd restarts it with the next session.

```sh
python3 -m unittest discover -s tests   # unit tests + a fake niri socket
```

## What this is not

- **Not dwindle or BSP.** niri has columns of stacked windows, not nested split
  trees, so a real dwindle layout can't be built on top of it.
- **No smart gaps, no focus-follows-mouse.** niri's IPC has no per-workspace
  gaps control and no pointer events.
- **Not continuous.** Autofill reacts to windows opening, closing and moving,
  not to your own resizing, so it never fights you.
- **Monitor changes alone don't retile.** niri's IPC has no output-change
  event. Press your retile key after plugging in a monitor.

## Planned

- **Auto-tabs**: windows of one group join a single tabbed column. This is
  deferred because grouping needs several focus-dependent actions that niri
  can't apply atomically, so a keypress in between could rearrange the wrong
  column. `modules.tabs = true` is rejected until it's reliable.
- **Fill the view after closing a window** (niri discussions #2815, #4327).
  This needs an IPC action that scrolls the view without moving focus, and
  niri 26.04 doesn't have one yet.

## Related projects

Other people have solved parts of this too:

| Project | Approach |
|---|---|
| [niri_tilemod](https://github.com/heyoeyo/niri_tweaks) | Stacks windows into rows automatically, with configurable stacking and single-window maximisation |
| [niritiling](https://github.com/Swarsel/niritiling) | Maximises a lone tiled window; optional column resizing and per-output column counts |
| [niri-ondemand-tiling](https://github.com/depau/niri-ondemand-tiling) | One-shot equal or proportional column fitting, run when you want it |
| [piri](https://github.com/Asthestarsfalll/piri) | Rust plugin host with scratchpads, window rules and workspace rules |

niri-autotile is for you if you want continuous auto-fill that keeps your manual
resizes, plus per-app rules and scratchpads, all in one dependency-free file.

## Troubleshooting

- **Nothing happens.** Check `systemctl --user status niri-autotile`. The unit
  needs `NIRI_SOCKET` in the systemd user environment, which niri's own systemd
  integration provides.
- **Wrong widths.** Run `niri-autotile check-config` and `niri-autotile plan`.
  Find app ids, titles and output names with `niri msg windows` and
  `niri msg outputs`.
- **Want plain niri for a moment?** Use `toggle`, or `toggle --workspace`.

Needs a niri with window layout data in IPC (tested with niri 26.04) and Python 3.11+.

## License

MIT
