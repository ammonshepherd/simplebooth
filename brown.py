#!/usr/bin/env python3
"""Photobooth for the Brown College Fall Semi-Formal 2026.

  python brown.py              run the photobooth
  python brown.py --preview    render preview/strip.png and preview/print_sheet.png
                               with sample photos (no camera or printer needed)

To use a different logo or font, put the file in this folder and change
LOGO or BOTTOM_FONT below.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)                 # simplebooth.py loads its files from here
sys.path.insert(0, str(HERE))

import strip

######################################################################
#     BROWN COLLEGE SETTINGS
######################################################################
strip.LOGO = 'Brown-College-standin-logo.png'
strip.BOTTOM_TEXT = "Brown College\nFall Semi-Formal 2026"

# Font for the bottom text: a .ttf/.otf file in this folder (just its file
# name, e.g. 'Lobster-Regular.ttf') or a full path to an installed font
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
