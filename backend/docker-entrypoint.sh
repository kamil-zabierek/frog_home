#!/bin/sh
# Kontener startuje jako root tylko po to, żeby oddać katalog danych użytkownikowi aplikacji
# (wolumen mógł powstać wcześniej, z plikami roota), a potem działa jako „app”.
set -e
if [ "$(id -u)" = 0 ]; then
  chown -R app:app /data
  exec setpriv --reuid=app --regid=app --init-groups "$@"
fi
exec "$@"
