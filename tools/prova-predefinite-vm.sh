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
# Indagine: da dove KDE legge il programma dei file di testo
echo "### diag XDG_CONFIG_DIRS=$XDG_CONFIG_DIRS"
for f in $(find /etc /usr/share /usr/local/share "$HOME/.config" "$HOME/.local/share" -name '*mimeapps.list' 2>/dev/null); do
    echo "### diag file $f: $(grep -h '^text/plain' "$f" | tr '\n' ' ')"
done
prova() { kbuildsycoca6 --noincremental >/dev/null 2>&1; echo "### diag $1: $(xdg-mime query default text/plain)"; }
prova adesso
printf '[Default Applications]\ntext/plain=org.kde.kwrite.desktop;\n' | sudo tee /etc/xdg/kde-mimeapps.list >/dev/null
prova con-kde-mimeapps
# Quali voci delle Scorciatoie finiscono col nome «SofiOS»
for f in /usr/share/kglobalaccel/*.desktop; do echo "### scorc $(basename "$f") | $(grep -m1 '^Name=' "$f") | $(grep -m1 '^Icon=' "$f")"; done
# Prova di GB (commit 0f8d539): la parte del gancio 0200 che sul disco pubblicato non c'è, e un file da un miliardo di byte
sudo kwriteconfig6 --file /etc/xdg/kdeglobals --group Locale --key BinaryUnitDialect 2
truncate -s 1000000000 /tmp/un-miliardo.bin
echo "### gb $(kreadconfig6 --file kdeglobals --group Locale --key BinaryUnitDialect)"
