# Native Wayland mode (Qtile)

Price check while PoE2 runs as a native Wayland client
(`PROTON_ENABLE_WAYLAND=1`). Upstream needs X11 for global hotkeys, key
injection, clipboard reads and window placement; none of those are available
to a normal Wayland client, so here the compositor does them:

```
Ctrl+D (Qtile, only while PoE2 is focused)
  └─ ee2-pricecheck X Y
       ├─ keytap: Ctrl+Alt+C through zwp_virtual_keyboard_v1 (real US keymap,
       │          so Wine reads the right keycodes; wtype's keymap does not work)
       ├─ wl-paste (data-control, works unfocused) until the item text appears
       └─ POST /wayland/item-text  → EE2 started with --wayland
                                      └─ maps "Exiled Exchange 2 Overlay";
                                         Qtile maximizes it over the game
Esc / click outside → EE2 unmaps the overlay → Qtile refocuses the game
```

## Requirements

- Qtile on Wayland with `zwp_virtual_keyboard_manager_v1` and
  `zwlr_data_control_manager_v1` (check with `wayland-info`)
- `python-pywayland`, `wl-clipboard`, `libxkbcommon` (`xkbcli`), `libnotify`

## Build

```sh
cd renderer && npm ci && npm run make-index-files && npm run build
cd ../main && npm ci && npm run build && npx electron-builder build --linux dir --publish never
```

## Run

Quit any other Exiled Exchange 2 first (they share the settings folder and a
single-instance lock), then:

```sh
wayland/ee2-wayland
```

`wayland/install-desktop-entry` adds an app-menu entry for it (user-level,
no root).

Qtile config: see the "PoE2 price check" block (hotkeys, overlay placement,
refocus) and the `Match(title="Exiled Exchange 2 Overlay")` float rule.

Logs: `$XDG_RUNTIME_DIR/ee2-pricecheck.log`. EE2 writes its port and an
access token to `$XDG_RUNTIME_DIR/ee2-wayland.json` (mode 0600); requests
without the token are rejected.

## Other compositors

Only the glue is Qtile-specific. The parts:

| Part | Depends on |
|---|---|
| EE2 `--wayland` mode | nothing compositor-specific: it listens for item text and maps a window titled `Exiled Exchange 2 Overlay` |
| `ee2-pricecheck` | `keytap` + `wl-paste`; takes the cursor position relative to the overlay as arguments |
| `keytap` | `zwp_virtual_keyboard_manager_v1` (wlroots compositors such as Sway, Hyprland, river, labwc) |
| `wl-paste` without focus | `ext/zwlr_data_control_manager_v1` (wlroots, KDE). Not GNOME |
| Qtile config block | Qtile |

Another compositor needs config that does what the Qtile block does:

1. Bind Ctrl+D (and Ctrl+Alt+D with `--focus`) to `ee2-pricecheck X Y`,
   ideally only while PoE2 (`steam_app_2694490`) is focused so other apps
   keep the key.
2. Pass the cursor position relative to the overlay's top-left corner. EE2
   uses it to put the panel on the side away from the cursor.
3. Float the `Exiled Exchange 2 Overlay` window over the game's screen, above
   the fullscreen game, and give it focus.
4. When that window closes, give focus back to the game.

Untested anywhere but Qtile. GNOME lacks the virtual keyboard and
data-control protocols, so this approach does not work there as is.

## Scope

Price check only (`Ctrl+D`, and `Ctrl+Alt+D` for the locked mode). Not
handled in this mode: the Shift+Space widget menu, always-visible widgets,
stash scrolling, and features that type into the game's chat or search.
