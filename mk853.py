#!/usr/bin/env python3
"""mk853 - lighting control for the Fantech MK853 MaxPower keyboard on Linux.

USB ID 258a:002a (Sino Wealth). Talks to the keyboard's vendor HID interface
(interface 1) with feature report 0x0a. Pure Python stdlib, no daemon.

  mk853 show                  current effect, speed, brightness
  mk853 modes                 list effects
  mk853 mode wave             set effect (name or hex id)
  mk853 speed 1               1 = fastest ... 5 = slowest
  mk853 brightness 5          0 = off, 1 = dimmest ... 5 = brightest
  mk853 off | on              lights off / restore what was there before off
  mk853 set wave -s 2 -b 4    several at once
"""
import argparse, fcntl, glob, os, sys

VID, PID = 0x258A, 0x002A
REPORT_ID, REPORT_LEN = 0x0A, 42
B_MODE, B_SPEED, B_BRIGHT = 1, 3, 4
SAVE = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "mk853", "saved.hex")

# effect id -> (name, description); mapped by hand on 2026-12-13
MODES = {
    0x01: ("static", "all keys on"),
    0x02: ("none", "lights off"),
    0x03: ("flash", "all keys flash"),
    0x04: ("static-inverse", "all on, pressed key goes dark"),
    0x05: ("wave", "rainbow wave"),
    0x06: ("wave-center", "wave out from the middle"),
    0x07: ("wave-center-double", "double wave from the middle"),
    0x08: ("sections", "sections switch off/on in a wave"),
    0x09: ("reactive", "pressed key lights up"),
    0x0A: ("reactive-row", "pressed key's row lights up"),
    0x0B: ("reactive-2", "pressed key lights up (variant)"),
    0x0C: ("ripple", "all on, ripple from pressed key"),
    0x0D: ("show-1", "light show"),
    0x0E: ("show-2", "light show"),
    0x0F: ("show-3", "light show"),
    0x10: ("show-4", "light show"),
    0x11: ("random", "random keys"),
    0x12: ("show-5", "light show"),
    0x13: ("wave-2", "wave (variant)"),
    0x14: ("zigzag", "zig-zag wave"),
    0x15: ("reactive-3", "pressed key lights up (variant)"),
    0x16: ("show-6", "light show"),
    0x17: ("wave-top", "slow wave from the top"),
    0x18: ("breathing", "fade in and out"),
    0x19: ("left-side", "left side lit"),
    0x1A: ("show-7", "light show"),
}
BY_NAME = {n: i for i, (n, _) in MODES.items()}

def _ioc(nr, size): return (3 << 30) | (size << 16) | (ord("H") << 8) | nr
HIDIOCSFEATURE = lambda n: _ioc(0x06, n)
HIDIOCGFEATURE = lambda n: _ioc(0x07, n)

def find_node():
    for h in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            with open(h + "/device/uevent") as f:
                if f"{VID:08X}:{PID:08X}" not in f.read():
                    continue
            with open(h + "/device/../bInterfaceNumber") as f:
                if int(f.read()) != 1:
                    continue
        except (OSError, ValueError):
            continue
        return "/dev/" + os.path.basename(h)
    sys.exit("mk853: keyboard 258a:002a not found")

class Keyboard:
    def __init__(self):
        node = find_node()
        try:
            self.fd = os.open(node, os.O_RDWR)
        except PermissionError:
            sys.exit(f"mk853: no permission for {node}; install 70-mk853.rules (see README)")
    def read(self):
        b = bytearray(REPORT_LEN); b[0] = REPORT_ID
        fcntl.ioctl(self.fd, HIDIOCGFEATURE(REPORT_LEN), b, True)
        return b
    def write(self, b):
        b = bytearray(b); b[0] = REPORT_ID
        fcntl.ioctl(self.fd, HIDIOCSFEATURE(REPORT_LEN), b, True)

def parse_mode(s):
    s = s.lower()
    if s in BY_NAME: return BY_NAME[s]
    try: v = int(s, 16)
    except ValueError: sys.exit(f"mk853: unknown mode '{s}' (try: mk853 modes)")
    if v not in MODES: sys.exit(f"mk853: mode id {s} out of range 01-1a")
    return v

def rng(lo, hi, what):
    def f(s):
        v = int(s)
        if not lo <= v <= hi: raise argparse.ArgumentTypeError(f"{what} must be {lo}-{hi}")
        return v
    return f

def describe(b):
    name = MODES.get(b[B_MODE], (f"unknown-{b[B_MODE]:02x}", ""))[0]
    return f"mode {name} ({b[B_MODE]:02x})  speed {b[B_SPEED]}  brightness {b[B_BRIGHT]}"

def main(argv=None):
    p = argparse.ArgumentParser(prog="mk853", description="Fantech MK853 lighting control")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("show"); sub.add_parser("modes"); sub.add_parser("on"); sub.add_parser("off")
    sub.add_parser("mode").add_argument("mode")
    sub.add_parser("speed").add_argument("value", type=rng(1, 5, "speed"))
    sub.add_parser("brightness").add_argument("value", type=rng(0, 5, "brightness"))
    s = sub.add_parser("set"); s.add_argument("mode", nargs="?")
    s.add_argument("-s", "--speed", type=rng(1, 5, "speed"))
    s.add_argument("-b", "--brightness", type=rng(0, 5, "brightness"))
    a = p.parse_args(argv)

    if a.cmd == "modes":
        for i, (n, d) in MODES.items(): print(f"  {i:02x}  {n:20} {d}")
        return
    kb = Keyboard(); b = kb.read()
    if a.cmd in (None, "show"):
        print(describe(b)); return
    if a.cmd == "off":
        if b[B_BRIGHT]:
            os.makedirs(os.path.dirname(SAVE), exist_ok=True)
            with open(SAVE, "w") as f: f.write(bytes(b).hex())
        b[B_MODE], b[B_BRIGHT] = 0x01, 0
    elif a.cmd == "on":
        try:
            with open(SAVE) as f: b = bytearray.fromhex(f.read().strip())
        except OSError:
            b[B_MODE], b[B_SPEED], b[B_BRIGHT] = 0x05, 3, 3
    elif a.cmd == "mode": b[B_MODE] = parse_mode(a.mode)
    elif a.cmd == "speed": b[B_SPEED] = a.value
    elif a.cmd == "brightness": b[B_BRIGHT] = a.value
    elif a.cmd == "set":
        if a.mode: b[B_MODE] = parse_mode(a.mode)
        if a.speed is not None: b[B_SPEED] = a.speed
        if a.brightness is not None: b[B_BRIGHT] = a.brightness
    kb.write(b)
    print(describe(kb.read()))

if __name__ == "__main__":
    main()
