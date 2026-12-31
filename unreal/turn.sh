#!/bin/bash
# turn.sh COMMAND...: one heavy graphics job at a time on this Mac. Scripts that
# already queue (editor.sh --cat, play.sh test, cat.sh) must not be wrapped again.
exec /usr/bin/lockf -k "/tmp/meow-graphics.lock" "$@"
