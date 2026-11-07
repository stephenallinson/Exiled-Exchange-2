#!/usr/bin/env python3
"""Send a key combo to the focused Wayland window via zwp_virtual_keyboard_v1.

Unlike wtype, this uploads the *real* layout (same as the physical keyboard)
and sends real evdev keycodes, so clients that ignore keymap switches (Wine's
Wayland driver) still see the right keys.

    keytap.py ctrl+alt+c
    keytap.py --layout us ctrl+c
    keytap.py --check ctrl+alt+c     # connect + upload keymap, send nothing

Note: callers must exit with os._exit() after send_combo(); pywayland
segfaults when it garbage-collects proxies on normal interpreter exit.
"""

import argparse
import os
import subprocess
import sys
import time

from pywayland.client.display import Display
from pywayland.protocol.wayland import WlKeyboard, WlSeat

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from virtual_keyboard_unstable_v1 import ZwpVirtualKeyboardManagerV1  # noqa: E402

# evdev keycodes (linux/input-event-codes.h)
MODS = {  # name -> (keycode, xkb modifier mask in a standard keymap)
    "shift": (42, 1 << 0),
    "ctrl": (29, 1 << 2),
    "alt": (56, 1 << 3),
    "super": (125, 1 << 6),
}
_ROWS = {16: "qwertyuiop", 30: "asdfghjkl", 44: "zxcvbnm"}
KEYS = {ch: start + i for start, row in _ROWS.items() for i, ch in enumerate(row)}
KEYS.update({str(d % 10): 1 + d for d in range(1, 11)})  # 1..9 -> 2..10, 0 -> 11
KEYS.update({"esc": 1, "enter": 28, "space": 57, "tab": 15})

PRESSED, RELEASED = 1, 0


def compile_keymap(layout: str) -> bytes:
    out = subprocess.run(
        ["xkbcli", "compile-keymap", "--layout", layout],
        check=True,
        capture_output=True,
    ).stdout
    return out + b"\0"


def now_ms() -> int:
    return int(time.monotonic() * 1000) & 0xFFFFFFFF


def parse_combo(combo: str) -> tuple[list[str], int]:
    parts = combo.lower().split("+")
    mods, key = parts[:-1], parts[-1]
    for m in mods:
        if m not in MODS:
            raise ValueError(f"unknown modifier: {m}")
    if key not in KEYS:
        raise ValueError(f"unknown key: {key}")
    return mods, KEYS[key]


def send_combo(combo: str, layout: str = "us", check: bool = False) -> None:
    mods, keycode = parse_combo(combo)

    display = Display()
    display.connect()
    found: dict = {}

    def on_global(registry, name, interface, _version):
        if interface == "wl_seat" and "seat" not in found:
            found["seat"] = registry.bind(name, WlSeat, 1)
        elif interface == "zwp_virtual_keyboard_manager_v1":
            found["mgr"] = registry.bind(name, ZwpVirtualKeyboardManagerV1, 1)

    registry = display.get_registry()
    registry.dispatcher["global"] = on_global
    display.roundtrip()
    if "mgr" not in found or "seat" not in found:
        raise RuntimeError("compositor lacks zwp_virtual_keyboard_manager_v1 or wl_seat")

    kb = found["mgr"].create_virtual_keyboard(found["seat"])

    keymap = compile_keymap(layout)
    fd = os.memfd_create("keytap-keymap", os.MFD_CLOEXEC)
    os.write(fd, keymap)
    os.lseek(fd, 0, os.SEEK_SET)
    kb.keymap(WlKeyboard.keymap_format.xkb_v1.value, fd, len(keymap))
    display.roundtrip()
    os.close(fd)

    if check:
        print(f"ok: keymap {len(keymap)} bytes accepted, would send {combo}", flush=True)
    else:
        mask = 0
        for m in mods:  # press modifiers in order
            code, bit = MODS[m]
            kb.key(now_ms(), code, PRESSED)
            mask |= bit
            kb.modifiers(mask, 0, 0, 0)
        display.flush()
        time.sleep(0.01)

        kb.key(now_ms(), keycode, PRESSED)
        display.flush()
        time.sleep(0.02)
        kb.key(now_ms(), keycode, RELEASED)
        display.flush()
        time.sleep(0.01)

        for m in reversed(mods):
            code, bit = MODS[m]
            kb.key(now_ms(), code, RELEASED)
            mask &= ~bit
            kb.modifiers(mask, 0, 0, 0)

    display.roundtrip()
    kb.destroy()
    display.roundtrip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("combo")
    ap.add_argument("--layout", default="us")
    ap.add_argument("--check", action="store_true", help="connect + upload keymap, send nothing")
    args = ap.parse_args()
    try:
        send_combo(args.combo, args.layout, args.check)
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr, flush=True)
        os._exit(1)
    os._exit(0)  # skip pywayland GC teardown (segfaults on proxy cleanup)


if __name__ == "__main__":
    main()
