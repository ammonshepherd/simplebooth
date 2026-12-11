# Simple Booth

Intended to be a really simple Python based Photobooth solution.
Mainly because I couldn't get the other options to work nicely with my printer.


# Running the booth
- `python simplebooth.py` runs the booth with the default Scholars' Lab logo and text.
- `python brown.py` runs it for the Brown College Fall Semi-Formal.
- Add `--preview` to an event script (or run `python preview_strip.py`) to render
  the strip and print sheet into `preview/` without the camera or printer.

The strip layout, default logo/text and printer alignment
(`PRINT_OFFSET_X/Y`, `BOTTOM_TEXT_MARGIN`) are in `strip.py`. For a new event,
copy `brown.py`, rename it, and change the logo and text.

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