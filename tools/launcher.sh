#!/bin/bash
# Start the photobooth.
#
#   tools/launcher.sh            default Scholars' Lab booth (simplebooth.py)
#   tools/launcher.sh myevent    an event's booth (events/myevent.py)
#
# The desktop shortcut (tools/photobooth.desktop) runs this.
#
# Everything the booth prints (including crash tracebacks) is appended to
# logs/booth-output.log, with a line when it starts and its exit status when
# it stops: 0 is a normal close (Escape), 134 an abort, 139 a hard crash.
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

mkdir -p "$ROOT/logs"
OUT="$ROOT/logs/booth-output.log"
# Keep it from growing forever: past 1 MB, move it to booth-output.log.1
if [ -f "$OUT" ] && [ "$(stat -c %s "$OUT")" -gt 1000000 ]; then
  mv -f "$OUT" "$OUT.1"
fi

echo "===== $(date '+%F %T') starting $SCRIPT" >> "$OUT"
"$ROOT/.venv/bin/python" "$SCRIPT" >> "$OUT" 2>&1
STATUS=$?
echo "===== $(date '+%F %T') $SCRIPT exited with status $STATUS" >> "$OUT"
exit $STATUS
