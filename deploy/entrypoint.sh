#!/usr/bin/env bash
# Starts a container: root lays out what belongs to `ceo`, then the server runs as `ceo`, since Claude Code runs no
# agent with its permissions open as root.
set -e

# The instance stands on a volume of its own, so a newer image serves the same agents. A new one is given the application's.
for part in promptgym skills promptworld.json; do
  [ -e "/instance/$part" ] || cp -a "/app/promptworld/$part" "/instance/$part"
done

# A login brought in at /creds is taken over as ceo's own, once: Claude Code renews it from then on, and the one brought in
# would sign the agents out at the next start. Read here, since only root can read it whatever user made it.
if [ -f /creds/.credentials.json ]; then
  cp -f /creds/.credentials.json /home/ceo/.claude/.credentials.json
  rm -rf /creds
fi
chown -R ceo:ceo /instance /home/ceo/.claude

# The environment is handed on as it is, a key in it among the rest, so none stands in a command line.
cd /app/promptworld
exec su -m -s /bin/bash ceo -c 'exec python3 -m server'
