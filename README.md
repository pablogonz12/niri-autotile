# niri-autotile

> **v4 development preview:** incomplete. Use v3 for production.

An optional Hyprland-style auto-fill daemon for [niri](https://github.com/YaLTeR/niri).
It automatically sizes columns to fill the output while preserving niri's scrolling
canvas, stacking and floating windows. It uses Python 3.11+ and no dependencies.

| Situation | Before | After |
|---|---|---|
| One column | Previous width | Full output |
| Two columns | Individually sized | Half each |
| Three columns on wide output | Individually sized | Third each |
| More than the limit | Canvas scrolls | New column gets the minimum share |

<!-- Demo placeholder: add a recording at docs/demo.gif -->
Demo GIF: `docs/demo.gif` (not yet recorded).

## Install

```sh
git clone https://github.com/pablogonz12/niri-autotile.git
cd niri-autotile
make install
systemctl --user daemon-reload
systemctl --user enable --now niri-autotile.service
```

The default prefix is `~/.local`; `make install PREFIX=/other/path` selects
another binary prefix. The unit uses `%h/.local/bin/niri-autotile`; adjust its
ExecStart for a different prefix. `make uninstall` removes installed files.
The included PKGBUILD can be built locally with `makepkg -si`.

Example niri keybinds:

```kdl
Mod+Alt+A { spawn "niri-autotile" "toggle"; }
Mod+Alt+R { spawn "niri-autotile" "retile"; }
```

## Commands

Run without arguments as a daemon. `--verbose` logs resizes, `--dry-run`
prints them without changing widths. `toggle`, `pause`, and `resume` control
the global pause; `toggle --workspace` toggles only the focused workspace.
Pause flags live in `$XDG_RUNTIME_DIR` and do not persist across logins.
`status` shows service and pause state. `retile` immediately applies a plan to
the focused workspace, even when paused; `plan` prints that same plan without
changing anything. `check-config` validates configuration; `--version` prints
the version. `systemctl --user reload niri-autotile` reloads configuration;
invalid reloads leave the old configuration active.

In this preview `retile --all` explicitly retiles all eligible workspaces.

## Layout ownership and focus (v4 preview)

```toml
[modules]
autofill = true
focus = true
scratchpad = false
tabs = false

[workspaces."work"]
layout = "none" # or "autofill"
```

Name matches take precedence over the workspace index. When `autofill` is
disabled or the owner is `none`, automatic and explicit retiles do nothing.
The opt-in focus module offers `focus-last` and `focus-or-spawn <app-id-regex>
-- <command...>`. Focus-last uses niri's focus timestamps when available and
falls back to niri's `FocusWindowPrevious` action. Bind e.g.:

```kdl
Alt+Tab { spawn "niri-autotile" "focus-last"; }
```

The IPC window data in niri 26.4
does not expose fullscreen/maximized flags; this preview only skips those
columns if a future IPC happens to provide `is_fullscreen` or `is_maximized`.
Manual resize detection is heuristic: changes near a recent daemon resize may
be mistaken for its own, and compositor layout changes may appear manual.

## Scratchpad

Declare a named holding workspace in niri's configuration:

```kdl
workspace "scratchpad"
Mod+grave { spawn "niri-autotile" "scratchpad" "toggle" "term"; }
```

```toml
scratchpad_workspace = "scratchpad"
[modules]
scratchpad = true
[scratchpads.term]
app_id = '^foot$'
command = ['foot']
width = 0.7
height = 0.7
```

Each scratchpad matches an `app_id`, `title`, or both, using Python regex
searches. `command` is an argument array; width and height are optional shares,
defaulting to 0.7. The first toggle starts an absent app. A visible match is
moved to the named workspace; a hidden or elsewhere match is moved to the
focused workspace, floated, sized, centered, and focused. A missing holding
workspace instead floats and centers the window in place. `check-config` warns
when it cannot find that workspace. To recover windows without the daemon,
use `scratchpad list` and `scratchpad show-all`. Multiple matches are listed
and recoverable, but toggle refuses to guess which one to hide.

## Planned

Automatic tabs are deferred: grouping requires several focus-sensitive IPC
actions and is not atomic, so concurrent user actions can rearrange the wrong
column. `modules.tabs = true` is rejected until this is reliable.

## What this is not

This is not a dwindle/BSP layout engine. It does not implement smart gaps or
focus-follows-mouse; niri IPC does not provide the necessary compositor controls.

## Related projects

| Project | Approach |
|---|---|
| [niri_tilemod](https://github.com/heyoeyo/niri_tweaks#niri_tilemodpy) | Automatically stacks windows into rows, with configurable stacking and single-window maximization. |
| [niritiling](https://github.com/Swarsel/niritiling) | Maximizes a lone tiled window; offers optional column resizing and output column counts. |
| [niri-ondemand-tiling](https://github.com/depau/niri-ondemand-tiling) | One-shot equal or proportional column fitting. |
| [piri](https://github.com/Asthestarsfalll/piri) | Rust extension with plugins including scratchpads, window rules and workspace rules. |

## Configuration

Copy `config.example.toml` to `$XDG_CONFIG_HOME/niri-autotile/config.toml`
(default `~/.config/niri-autotile/config.toml`). All keys are optional:

| Key | Default | Meaning |
|---|---|---|
| `wide_output_width` | 2400 | Logical pixel threshold for wide outputs |
| `max_columns_wide` | 3 | Maximum columns to fill on wide outputs |
| `max_columns_narrow` | 2 | Maximum columns to fill on narrow outputs |
| `skip_app_ids` | gamescope, steam_app_, mpv, vlc, org.videolan.VLC | App ID prefixes that skip the entire workspace, including floating windows |
| `tolerance` | 0.03 | Fractional difference below which no resize is sent |
| `debounce` | 0.004 | Event coalescing delay in seconds |
| `manual_resize` | `keep-until-change` | `never-touch` protects manually resized columns until the window closes or the daemon restarts |
| `outputs` | empty | Per-output tables; `max_columns` overrides the auto limit |
| `rules` | empty | Ordered array of rule tables |

Positive integer limits are required; tolerance is between 0 and 1 and debounce
is nonnegative. Unknown keys and invalid types are errors.

`[[rules]]` requires `app_id`, a Python regex searched anywhere in the app ID,
and at least one action. Optional `title` is another searched Python regex. The
first matching rule specifying each action wins:

* `skip = true`: leave the entire workspace untouched.
* `alone_width = 0.6667`: share when this is the only column; optional
  `min_output_width = 3000` applies only to this action.
* `width = 0.28`: fixed share while sharing; other columns split the remainder.

Shares must be greater than zero and at most one. If fixed widths consume all
available space, or every column has a fixed width, equal shares are used
instead. Rules size each column by its top window; skip checks all windows.
For example, a readable lone terminal and Steam chat side panel:

```toml
[outputs."DP-1"]
max_columns = 4

[[rules]]
app_id = '^(foot|kitty)$'
alone_width = 0.6667
min_output_width = 3000

[[rules]]
app_id = '^steam$'
title = '(?i)^(?!.*(?:^steam$|settings|propert|offer|install|screenshot|activation|guard|update|backup|controller|big picture|sign in|login|error|warning|download|add a game|news)).+'
width = 0.28
```

## How it works

A persistent niri IPC request socket and an event stream track window changes.
Events are coalesced for 4 ms by default; pending layouts are retried briefly.
For each workspace, top windows represent their columns; widths within tolerance
are left alone. New columns beyond the limit receive `1 / max_columns`, leaving
the existing scrolling layout intact. Manual resizing remains until a later
relevant event. Games and video workspaces are skipped by default.

## FAQ and troubleshooting

* **Nothing happens?** Check `systemctl --user status niri-autotile` and
  `journalctl --user -u niri-autotile`; ensure `NIRI_SOCKET` is in the systemd
  user environment and the service is running in a niri session.
* **Wrong widths?** Run `niri-autotile check-config` and `niri-autotile plan`;
  inspect app IDs, titles and logical output names with `niri msg`.
* **Want plain scrolling temporarily?** Use `toggle` or `toggle --workspace`.
* **Limitations:** widths are approximations affected by niri gaps and borders;
  rules match top windows only except skip; output changes alone do not trigger
  a retile. Overflow closes do not rebalance until within the limit. Workspace
  pause flags are session-local and may outlive a deleted workspace ID.

MIT license.
