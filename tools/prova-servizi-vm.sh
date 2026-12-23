#!/bin/sh
# Elenca nella macchina virtuale i servizi davvero accesi (di sistema, dell'utente, del desktop)
if [ -z "$SERIALE" ]; then SERIALE=1 sh "$0" "$@" 2>&1 | sudo tee /dev/ttyS0 >/dev/null; exit 0; fi
systemctl list-units --type=service --state=running --no-legend --plain | awk '{u=$1; $1=$2=$3=$4=""; print "### serv sistema " u " |" $0}'
systemctl --user list-units --type=service --state=running --no-legend --plain | awk '{u=$1; $1=$2=$3=$4=""; print "### serv utente " u " |" $0}'
systemctl list-unit-files --type=service --state=enabled --no-legend | awk '{print "### serv abilitato " $1}'
echo "### serv desktop $(busctl --user call org.kde.kded6 /kded org.kde.kded6 loadedModules)"
echo "### serv fine"
