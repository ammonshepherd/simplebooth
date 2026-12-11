# Simple Booth

Intended to be a really simple Python based Photobooth solution.
Mainly because I couldn't get the other options to work nicely with my printer.

It runs on a Raspberry Pi 4 with a Pi camera, an arcade button, a Mitsubishi
CK60D70D707D photo printer and a USB LED light.


# Folders
| Folder | What's in it | In git? |
|---|---|---|
| (main folder) | the booth (`simplebooth.py`), strip layout (`strip.py`), preview, default logo and icon | yes |
| `events/` | `template.py`, plus each event's script and logo | template only |
| `fonts/` | fonts for the bottom text, with their licenses | yes |
| `config/` | the Google service account key (see `config/README.md`) | **no** |
| `tools/` | `launcher.sh`, the desktop shortcut, `auth_test.py` (Drive upload check) | yes |
| `logs/` | `photobooth.log` (rotated at 1 MB, last 5 kept) and `booth-output.log` | no |


# Running the booth
**Make sure the photo light is off before starting the booth** (see
[Photo light](#photo-light)).

- Double-click **Photobooth** on the Pi's desktop, or run `tools/launcher.sh`.
  Add an event name to run that event: `tools/launcher.sh myevent` runs
  `events/myevent.py`. To install the shortcut:
  `cp tools/photobooth.desktop ~/Desktop/`
- `python simplebooth.py` or `python events/<event>.py` also work, but then
  the booth's output isn't saved to `logs/booth-output.log`.
- Add `--preview` to an event script (or run `python preview_strip.py`) to render
  the strip and print sheet into `preview/` without the camera or printer.
- Press **Escape** to close the booth.

## What happens in a session
1. The button is pressed: "Get ready to take 3 pictures!" for 3 seconds.
2. The light turns on, the booth counts down and takes three photos, and the
   light turns off.
3. The strip is built and sent to the printer (if it's connected).
4. If the Pi is online, the strip is uploaded to Google Drive and a QR code to
   download it is shown for 20 seconds.
5. "Please wait while the picture is printing" stays up until the strip is out.
6. Back to the start screen, with the button blinking.

Button presses during a session are ignored. If the Pi is offline or the
upload fails, the booth carries on without the QR code. Every strip is also
kept on the Pi in `~/Pictures/simplebooth_pictures/`, one folder per session.

## Settings
In `simplebooth.py`:

| Setting | What it does |
|---|---|
| `FOLDER_ID` | Google Drive folder the strips are uploaded to (currently *simplebooth_photos*) |
| `PRINTER_NAME` | CUPS name of the printer |
| `PRINT_FINISH_SECONDS` | how long "Please wait" stays up after the printer has the job (the strip comes out ~10 s later) |
| `PRINT_WAIT_MAX` | longest the booth waits for a print before going back to the start screen |
| `LIGHT_PIN`, `LIGHT_TAP_SECONDS` | the light's GPIO pin and how long each "press" lasts |
| `BUTTON_PIN`, `LED_PIN` | the arcade button and its LED |

The strip layout, default logo/text and printer alignment
(`PRINT_OFFSET_X/Y`, `BOTTOM_TEXT_MARGIN`) are in `strip.py`.

## Setting up an event
1. Copy the template: `cp events/template.py events/myevent.py`
2. Put the event's logo in `events/` and, if it needs one, a font in `fonts/`.
3. In `events/myevent.py`, set the logo and font file names, the bottom text
   and the text color.
4. Check it with `python events/myevent.py --preview`, then run
   `tools/launcher.sh myevent` at the event (or point the desktop shortcut's
   `Exec=` line at it).

Everything in `events/` except the template is ignored by git, so event
scripts and logos stay on the Pi and out of the repo. Fonts in `fonts/` are
shared by all events; include each font's license file next to it.


# Google Drive
Strips are uploaded with a Google service account (project
`simplebooth-370217`). Its key goes in `config/service_account.json`, which is
never committed. The service account must be able to write to the
`FOLDER_ID` folder.

To check the upload works: `.venv/bin/python tools/auth_test.py`. It uploads
`simplebooth-icon.png` to the folder as `simplebooth_upload_test.png` (delete
it afterwards).


# Logs and troubleshooting
In `logs/`:
- `photobooth.log`: what the booth did, with timestamps. Any error nothing
  else catches is logged as `CRITICAL` with its traceback.
- `booth-output.log`: everything the booth printed, written by
  `tools/launcher.sh`, with a line when it starts and its exit status when it
  stops. Exit status 0 is a normal close (Escape), 134 an abort and 139 a hard
  crash; a hard crash also shows where each thread was.


# Wiring
Physical pin numbers are on the Pi's 40-pin header (https://pinout.xyz).

| Part | GPIO | Physical pin |
|---|---|---|
| Arcade button | GPIO4 | 7 (and GND on 9) |
| Button LED | GPIO17 | 11 (and GND on 9) |
| Photo light (transistor base, through 1kΩ) | GPIO27 | 13 (and GND on 14) |

## Photo light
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

Each tap toggles the light, and the booth can't see whether it's on: it only
counts its own taps. So:
- Make sure the light is **off** when the booth starts. If it was on, every
  session will be backwards (off for the photos, on afterwards); press the
  light's button once by hand to fix it.
- Don't switch the light by hand while the booth is running.
- If the booth is closed with Escape during the photos, it turns the light off
  first.

See [To do](#to-do) for a way to let the booth check the light itself.


# Updating the Pi
The Pi's copy is a clone of this repo at `/home/pi/simplebooth`, on `main`,
with nothing changed outside `events/`, `config/` and `logs/` (all ignored by
git). To deploy:
```
cd ~/simplebooth
git status          # should show nothing
git pull --ff-only
```
Restart the booth afterwards. The Pi's git is old (2.20): use
`git checkout -- <file>` rather than `git restore`.


# For developers
- Tk isn't thread-safe. The photo session runs in a background thread and
  changes the screen only through `on_screen(...)`, which runs the change on
  the main thread and waits for it. Keep it that way: don't call Tk directly
  from `photo_session()` or anything it calls.
- `strip.py` has no Pi-only imports, so the strip layout can be worked on
  anywhere with `preview_strip.py` (only Pillow is needed).


# To do
- [ ] **Sense the photo light's state.** Wire the light board's L1 pad (low =
  light on) through a second transistor or an optocoupler into a free GPIO
  input. Then the booth can check whether the light is on instead of
  counting its own taps, and a light switched by hand can't make sessions
  run backwards. Needs the wiring first; the code change is small.
- [ ] **Button LED doesn't blink.** The Pi does drive GPIO17 (physical pin
  11): tested on 2026-12-11, the pin switches on and off and the booth's
  blink code runs. So the fault is most likely in the hardware: check the
  wire to pin 11, the ground on pin 9, the LED's resistor and the LED itself
  (pin 11 should read ~3.3V when on).


# Changes on 2026-12-11
- Photo light control: the light is tapped on for the photos and off after,
  and turned off if the booth is closed mid-session.
- Event template (`events/template.py`) replaces the Brown College script;
  shared fonts in `fonts/`; default logo is `UVA-logo.png`.
- Credentials moved to `config/` (only the service account key is left; the
  old PyDrive/OAuth files were deleted); helper scripts moved to `tools/`; new
  launcher and desktop shortcut.
- Uploads go to the *simplebooth_photos* Drive folder.
- The internet check now works and runs every session; a failed upload no
  longer quits the booth.
- "Please wait" stays up until the strip is actually out.
- Screen changes happen only on the main thread; presses during a session
  are ignored.
- Logging: rotated `logs/photobooth.log` with seconds in the timestamps,
  uncaught errors logged, booth output and crashes saved in
  `logs/booth-output.log`.
- Cleanup: removed dead code, unused images, unused packages in
  `requirements.txt`, and old branches.


# Other options
- pibooth: https://documentation.pibooth.org/en/latest/
- https://www.hackster.io/ericBcreator/photo-booth-powered-by-a-raspberry-pi-23b491
- https://github.com/sabat54i/photoboothdiy


# helpful sites
- https://gpiozero.readthedocs.io/en/stable/recipes.html#button-controlled-camera
