#!/bin/sh
# Prova nella macchina virtuale di «Applicazioni predefinite»: ripete la parte del gancio 0400 che sul disco pubblicato non c'è
if [ -z "$SERIALE" ]; then SERIALE=1 sh "$0" "$@" 2>&1 | sudo tee /dev/ttyS0 >/dev/null; exit 0; fi
for f in /usr/share/applications/okularApplication_*.desktop; do
    d=/usr/local/share/applications/$(basename "$f")
    grep -v -E '^(Name|GenericName|Comment|Icon)(\[[^]]*\])?=' "$f" | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nName=Lettore PDF\nIcon=sofios-pdf/' | sudo tee "$d" >/dev/null
done
sudo update-desktop-database /usr/local/share/applications
kbuildsycoca6 --noincremental >/dev/null 2>&1
echo "### pred testo=$(xdg-mime query default text/plain) pdf=$(xdg-mime query default application/pdf)"
