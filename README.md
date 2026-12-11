# Simple Booth

Intended to be a really simple Python based Photobooth solution.
Mainly because I couldn't get the other options to work nicely with my printer.


# Folders
| Folder | What's in it | In git? |
|---|---|---|
| (main folder) | the booth (`simplebooth.py`), strip layout (`strip.py`), preview, default logo and icon | yes |
| `events/` | `template.py`, plus each event's script and logo | template only |
| `fonts/` | fonts for the bottom text, with their licenses | yes |
| `config/` | credentials: Google service account key and old OAuth files (see `config/README.md`) | **no** |
| `tools/` | `launcher.sh`, the desktop shortcut, `auth_test.py` (Drive upload check) | yes |
| `logs/` | `photobooth.log` and older rotated logs (1 MB each, last 5 kept) | no |

# Running the booth
- Double-click **Photobooth** on the Pi's desktop, or run `tools/launcher.sh`
  (add an event name to run `events/<name>.py`). To install the shortcut:
  `cp tools/photobooth.desktop ~/Desktop/`
- `python simplebooth.py` runs the booth with the default Scholars' Lab logo and text.
- `python events/<event>.py` runs it with an event's logo and text (see below).
- Add `--preview` to an event script (or run `python preview_strip.py`) to render
  the strip and print sheet into `preview/` without the camera or printer.

The strip layout, default logo/text and printer alignment
(`PRINT_OFFSET_X/Y`, `BOTTOM_TEXT_MARGIN`) are in `strip.py`.

## Setting up an event
1. Copy the template: `cp events/template.py events/myevent.py`
2. Put the event's logo in `events/` and, if it needs one, a font in `fonts/`.
3. In `events/myevent.py`, set the logo and font file names, the bottom text
   and the text color.
4. Check it with `python events/myevent.py --preview`, then run
   `python events/myevent.py` at the event.

Everything in `events/` except the template is ignored by git, so event
scripts and logos stay on the Pi and out of the repo. Fonts in `fonts/` are
shared by all events; include each font's license file next to it.

# Photo light
The booth turns a USB LED light on when the photos start and off after the last
one, by "pressing" the light's power button (K2 on its "T55 V2.1" control board)
with an NPN transistor (P2N2222A; flat face toward you, legs down: C - B - E).

| Transistor leg | Connects to |
|---|---|
| Collector | the K2 tab that reads ~4.4V |
| Base | 1kΩ resistor to Pi GPIO27 (physical pin 13) |
| Emitter | a K2 0V tab **and** Pi GND (physical pin 14) |

Optional: a 10kΩ resistor from base to emitter. Never connect a Pi GPIO pin
directly to the light's board: Pi pins are 3.3V only.

Each tap toggles the light, and the booth can't tell whether it's on, so make
sure the light is **off** when the booth starts. `LIGHT_PIN` and
`LIGHT_TAP_SECONDS` are in `simplebooth.py`.

# Other options
- pibooth: https://documentation.pibooth.org/en/latest/
- https://www.hackster.io/ericBcreator/photo-booth-powered-by-a-raspberry-pi-23b491
- https://github.com/sabat54i/photoboothdiy


# helpful sites
- https://gpiozero.readthedocs.io/en/stable/recipes.html#button-controlled-camera