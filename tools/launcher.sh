#!/bin/bash
# Start the photobooth.
#
#   tools/launcher.sh            default Scholars' Lab booth (simplebooth.py)
#   tools/launcher.sh myevent    an event's booth (events/myevent.py)
#
# The desktop shortcut (tools/photobooth.desktop) runs this.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

if [ -n "$1" ]; then
  SCRIPT="events/${1%.py}.py"
else
  SCRIPT="simplebooth.py"
fi

if [ ! -f "$SCRIPT" ]; then
  echo "No such booth script: $ROOT/$SCRIPT" >&2
  exit 1
fi

exec "$ROOT/.venv/bin/python" "$SCRIPT"
