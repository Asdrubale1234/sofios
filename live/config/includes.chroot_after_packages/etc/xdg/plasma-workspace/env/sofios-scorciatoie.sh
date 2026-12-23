#!/bin/sh
# scorciatoie arrivate da un altro computer: si applicano prima che KDE parta (questo file viene letto, non usare «exit»)
[ -x /usr/local/bin/sofios-impostazioni ] && /usr/local/bin/sofios-impostazioni --accesso || true
