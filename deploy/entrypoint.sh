#!/bin/sh
# Volumes are often mounted owned by root: fix that, then run as an ordinary user.
set -e
if [ "$(id -u)" = 0 ]; then
  chown tusk "$TT_DATA_DIR"
  exec setpriv --reuid=tusk --regid=tusk --clear-groups tt-server "$@"
fi
exec tt-server "$@"
