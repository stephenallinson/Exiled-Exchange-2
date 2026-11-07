# ![Perfect Jewelers Orb](./renderer/public/images/jeweler.png) Exiled Exchange 2

[![GitHub Downloads (specific asset, latest release)](https://img.shields.io/github/downloads/kvan7/exiled-exchange-2/latest/Exiled-Exchange-2-Setup-1.0.101.exe?style=plastic&link=https%3A%2F%2Ftooomm.github.io%2Fgithub-release-stats%2F%3Fusername%3Dkvan7%26repository%3DExiled-Exchange-2)](https://tooomm.github.io/github-release-stats/?username=kvan7&repository=Exiled-Exchange-2)
[![GitHub Tag](https://img.shields.io/github/v/tag/kvan7/exiled-exchange-2?style=plastic&label=latest%20version)](https://github.com/Kvan7/Exiled-Exchange-2/releases/latest)
[![GitHub commits since latest release (branch)](https://img.shields.io/github/commits-since/kvan7/exiled-exchange-2/latest/dev?style=plastic)](https://github.com/Kvan7/Exiled-Exchange-2/commits/dev/)
[![Translation status](https://translate.codeberg.org/widget/exiled-exchange-2/svg-badge.svg)](https://translate.codeberg.org/engage/exiled-exchange-2/)

Path of Exile 2 overlay program for price checking items, among many other loved features.

Fork of [Awakened PoE Trade](https://github.com/SnosMe/awakened-poe-trade).

> [!NOTE]
> **This is an unofficial fork that adds a native Wayland mode.** It is not
> affiliated with or supported by the upstream project. For normal use, get
> Exiled Exchange 2 from the official links below.

## Native Wayland mode (this fork)

Upstream Exiled Exchange 2 depends on X11 for four things: global hotkeys,
sending Ctrl+Alt+C to the game, reading the clipboard while unfocused, and
placing its overlay over the game window. That works when both the game and
EE2 run under XWayland, but not when PoE2 runs as a native Wayland client
(Proton with `PROTON_ENABLE_WAYLAND=1`, needed for HDR). A normal Wayland
client isn't allowed to do any of those four things.

This fork moves those jobs to the compositor, which is allowed to do them,
and leaves EE2 to do only what it is good at: parsing the item and showing
prices.

| Job | Upstream (X11) | This fork (`--wayland`) |
|---|---|---|
| Hotkey | uiohook / `globalShortcut` | compositor key binding, active only while PoE2 is focused |
| Copy the item | uiohook fakes Ctrl+Alt+C | `wayland/keytap` virtual keyboard (`zwp_virtual_keyboard_v1`) |
| Read the item | Electron clipboard | `wl-paste` (data-control protocol, works unfocused) |
| Hand it to EE2 | in-process | `POST /wayland/item-text` on EE2's local server (token-protected) |
| Show the overlay | `electron-overlay-window` (X11) | compositor rule floats the window titled `Exiled Exchange 2 Overlay` over the game |

The price-check logic and the UI are unchanged. Currently tested on Qtile
(Wayland) with price check only. Setup, build and compositor config are in
[wayland/README.md](./wayland/README.md).

The ONLY official download sites are <https://kvan7.github.io/Exiled-Exchange-2/download> or <https://github.com/Kvan7/Exiled-Exchange-2/releases>, any other locations are not official and may be malicious.

## Moving from POE1/Awakened PoE Trade

1. Download latest release from [releases](https://github.com/Kvan7/exiled-exchange-2/releases)
2. Run installer
3. Run Exiled Exchange 2
4. Launch PoE2 to generate correct files
5. Quit PoE2 and EE2 after seeing the banner popup that EE2 loaded
6. Copy `apt-data` from `%APPDATA%\awakened-poe-trade` to `%APPDATA%\exiled-exchange-2` to copy your previous settings
  - Resulting directory structure should look like this:
  - `%APPDATA%\exiled-exchange-2\apt-data\`
    - `config.json`
7. Edit `config.json` and change the value of "windowTitle": "Path of Exile" to instead be "Path of Exile 2", otherwise it will open only for poe1
8. Start Exiled Exchange 2 and PoE2

## FAQ

<https://kvan7.github.io/Exiled-Exchange-2/faq>

## Tool showcase

| Gem                                                | Rare                                                 | Unique                                                   | Currency                                                     |
| -------------------------------------------------- | ---------------------------------------------------- | -------------------------------------------------------- | ------------------------------------------------------------ |
| ![Gem Check](./docs/reference-images/GemCheck.png) | ![Rare Check](./docs/reference-images/RareCheck.png) | ![Unique Check](./docs/reference-images/UniqueCheck.png) | ![Currency Check](./docs/reference-images/CurrencyCheck.png) |

### Development

See [DEVELOPING.md](./DEVELOPING.md)

### Acknowledgments

- [awakened-poe-trade](https://github.com/SnosMe/awakened-poe-trade)
- [libuiohook](https://github.com/kwhat/libuiohook)
- [RePoE](https://github.com/brather1ng/RePoE)
- [poeprices.info](https://www.poeprices.info/)
- [poe.ninja](https://poe.ninja/)

![graph](https://i.imgur.com/MATqhv7.png)
