# mk853-rgb

Lighting control for the **Fantech MK853 MaxPower** mechanical keyboard on Linux.
Fantech only ships Windows software, and OpenRGB doesn't support this board. This
tool sets the effect, speed and brightness straight over USB HID.

- USB ID `258a:002a` (Sino Wealth), shown by `lsusb` as *SINO WEALTH Fantech MaxPower MK853 Gaming Keyboard*
- Single Python file, standard library only, no daemon
- Settings are stored in the keyboard and survive replugging

> Colour can't be set. This board uses fixed-colour ("rainbow") LEDs, with each key's colour set in hardware.

## Install

```sh
git clone https://github.com/tabbyyyyyyy/mk853-rgb.git
cd mk853-rgb
sudo ./install.sh     # installs udev rule + ~/.local/bin/mk853
```

Without sudo, `./install.sh` only installs the command. Your user then can't open the device until the udev rule `70-mk853.rules` is in `/etc/udev/rules.d/`.

## Usage

```sh
mk853 show                    # mode wave (05)  speed 1  brightness 3
mk853 modes                   # list all effects
mk853 mode breathing          # by name ...
mk853 mode 18                 # ... or hex id
mk853 speed 1                 # 1 = fastest ... 5 = slowest
mk853 brightness 5            # 0 = off, 1 = dimmest ... 5 = brightest
mk853 set wave -s 2 -b 4      # several at once
mk853 off                     # lights off (remembers current setting)
mk853 on                      # restore what was there before `off`
```

Turn the lights off at night with a systemd user timer or cron (`mk853 off` / `mk853 on`).

## Effects

| id | name | looks like |
|----|------|-----------|
| 01 | static | all keys on |
| 02 | none | lights off |
| 03 | flash | all keys flash |
| 04 | static-inverse | all on, pressed key goes dark |
| 05 | wave | rainbow wave |
| 06 | wave-center | wave out from the middle |
| 07 | wave-center-double | double wave from the middle |
| 08 | sections | sections switch off/on in a wave |
| 09 | reactive | pressed key lights up |
| 0a | reactive-row | pressed key's row lights up |
| 0b | reactive-2 | pressed key lights up (variant) |
| 0c | ripple | all on, ripple from pressed key |
| 0d | show-1 | light show |
| 0e | show-2 | light show |
| 0f | show-3 | light show |
| 10 | show-4 | light show |
| 11 | random | random keys |
| 12 | show-5 | light show |
| 13 | wave-2 | wave (variant) |
| 14 | zigzag | zig-zag wave |
| 15 | reactive-3 | pressed key lights up (variant) |
| 16 | show-6 | light show |
| 17 | wave-top | slow wave from the top |
| 18 | breathing | fade in and out |
| 19 | left-side | left side lit |
| 1a | show-7 | light show |

`00` behaves like `01` (static). Ids above `1a` turn the lights off.

## Protocol

Everything goes through vendor feature report **0x0a** (42 bytes) on HID interface 1:

| byte | meaning |
|------|---------|
| 0 | report id `0x0a` |
| 1 | effect id (table above) |
| 2 | `0x0d` on every unit seen, no visible effect |
| 3 | speed, 1 (fast) – 5 (slow) |
| 4 | brightness, 0 (off) – 5 |
| 5–41 | zero; writes are ignored |

The tool reads the report with `HIDIOCGFEATURE`, changes the bytes, and writes it back with `HIDIOCSFEATURE`. Feature report `0x09` (504 bytes) holds the keymap. This tool never touches it.

The effect table was mapped by hand by cycling through the ids. If you see an effect described better, open an issue or PR.

## Other Sino Wealth boards

Other keyboards report `258a:002a` too (some Redragon, Machenike and no-name boards). If yours does, `mk853 show` is read-only and safe to try. Please report whether it works.

## License

MIT
