#!/usr/bin/env python3
"""Template for running the photobooth at an event.

Copy this file to a new name in this folder, then change the settings below:

  cp events/template.py events/myevent.py

  python events/myevent.py             run the photobooth
  python events/myevent.py --preview   render preview/strip.png and
                                       preview/print_sheet.png with sample
                                       photos (no camera or printer needed)

Put the event's logo in this folder (events/) and any font in fonts/, then
set LOGO and BOTTOM_FONT to their file names. Everything in events/ except
this template stays out of git, so event scripts and logos don't clutter
the repo. Any setting you leave out keeps its default from strip.py.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)                 # simplebooth.py loads its files from here
sys.path.insert(0, str(ROOT))

import strip

######################################################################
#     EVENT SETTINGS
######################################################################
# Logo under the photos: a file in events/ (or the main folder). Any size or
# shape; it's scaled to fit. PNGs with a transparent background work best.
strip.LOGO = 'UVA-logo.png'

# Text at the very bottom of the strip. Use \n to break it into lines.
strip.BOTTOM_TEXT = "Event Name 2026"

# Font for the bottom text: a .ttf/.otf file name in fonts/ (e.g.
# 'Italianno-Regular.ttf') or a full path to an installed font
# (run `fc-list` on the Pi to see installed fonts).
strip.BOTTOM_FONT = "/usr/share/fonts/truetype/freefont/Bangers-Regular.ttf"
strip.BOTTOM_FONT_SIZE = 100       # starting size; shrinks if a line is too wide
strip.TEXT_COLOR = (35, 45, 75)    # (red, green, blue), 0-255

if __name__ == "__main__":
  if "--preview" in sys.argv:
    sys.argv.remove("--preview")
    import preview_strip
    preview_strip.main()
  else:
    import simplebooth  # starts the photobooth
