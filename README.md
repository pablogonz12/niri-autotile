# niri-autotile

Hyprland-style auto-fill for [niri](https://github.com/niri-wm/niri), without
giving up niri's infinite scrolling canvas.

niri never resizes your columns by itself: open a second window and you get
two half-width columns plus empty space, or a column that scrolls off screen.
`niri-autotile` watches niri's event stream and, whenever a tiled window opens,
closes, moves to another workspace or toggles floating, resizes that
workspace's columns so they fill the monitor:

| Columns on the workspace | Result (wide monitor) |
|---|---|
| 1 | full width |
| 2 | halves |
| 3 | thirds |
| 4 or more | the new column opens at a third, the canvas scrolls like normal niri |

Narrow monitors (under 2400 logical px by default, e.g. a laptop at 1.4×
scale) fill with up to 2 columns before scrolling.

- **Manual resizes are kept** until the next window opens or closes on that
  workspace. It never reacts to your own resizing.
- **Games and video players are left alone**: a workspace containing
  `gamescope`, `steam_app_*`, `mpv` or VLC is never touched.
- **Stacked windows** (several windows in one column) count as one column.
- **Floating windows** are ignored.
- **No focus or scrolling changes**: windows are resized by id through niri IPC.
- **Pause/resume** with a key binding.

It's a single Python file with no dependencies beyond Python 3.11+ (for
`tomllib`) and niri. No compositor patches.

## Install

```sh
git clone https://github.com/pgm1207/niri-autotile
cd niri-autotile
install -Dm755 niri-autotile ~/.local/bin/niri-autotile
install -Dm644 niri-autotile.service ~/.config/systemd/user/niri-autotile.service
systemctl --user daemon-reload
systemctl --user enable --now niri-autotile.service
```

The service starts with your niri session (`graphical-session.target`, like
niri's own systemd integration) and restarts if it crashes.

Add a pause/resume binding to your niri config:

```kdl
binds {
    Mod+Alt+A repeat=false hotkey-overlay-title="Auto-tiling: pause / resume" { spawn "~/.local/bin/niri-autotile" "toggle"; }
}
```

Pausing creates `$XDG_RUNTIME_DIR/niri-autotile.off`, so it resets on logout.

## Configure

Optional. Copy [`config.example.toml`](config.example.toml) to
`~/.config/niri-autotile/config.toml`, change what you need, then
`systemctl --user restart niri-autotile`. Unknown keys are rejected so typos
don't silently do nothing.

| Key | Default | Meaning |
|---|---|---|
| `wide_output_width` | `2400` | Logical width from which a monitor counts as wide |
| `max_columns_wide` | `3` | Columns that fill a wide monitor before scrolling |
| `max_columns_narrow` | `2` | Same for narrow monitors |
| `skip_app_ids` | games, mpv, VLC | App-id prefixes whose workspace is never touched |
| `tolerance` | `0.03` | Columns within 3% of the target are not resized |
| `debounce` | `0.08` | Seconds to let niri place a new window first |

## Requirements

- niri with `niri msg action set-window-width --id` and window layout info in
  IPC (`layout.pos_in_scrolling_layout`). Tested with niri 26.04 and niri-git
  26.04.r224.
- Python 3.11 or newer.

## How it works

1. `niri msg -j event-stream` delivers window open/close/change events.
2. Events are debounced per workspace (80 ms) so niri can finish placing the
   window.
3. For that workspace it reads windows, workspaces and outputs over IPC,
   picks one window per column and computes the target share (1/n, or
   1/max for an overflowing new column).
4. Columns more than 3% away from the target get
   `niri msg action set-window-width --id <id> <share>%`.

The decision logic is a pure function (`plan()`) covered by unit tests:

```sh
python3 -m unittest discover -s tests
```

## Limitations

- Changes happen on open/close, not continuously. That's deliberate, so it
  never fights a manual resize.
- niri's `default-column-width` window rules apply when a window opens, then
  get adjusted by the fill rules. Pause it (or add the app to
  `skip_app_ids`) if you want an app's rule to win.
- No dwindle/master split layouts: niri has columns, so this is
  "fill the screen, then scroll".

## License

MIT
