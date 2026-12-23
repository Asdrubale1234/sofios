#!/bin/sh
# Prova nella macchina virtuale di «Non disturbare». Si lancia a passi: $1 = prepara | primo | secondo | spegni
# tutto quello che scrive esce dalla porta seriale (i comandi di Alt+F2 non conoscono le pipe)
if [ -z "$SERIALE" ]; then SERIALE=1 sh "$0" "$@" 2>&1 | sudo tee /dev/ttyS0 >/dev/null; exit 0; fi
C="$HOME/.config/sofios"; mkdir -p "$C"
stato() {
    echo "### dnd $1 servizio=$(systemctl --user is-active sofios-nondisturbare) inibito=$(busctl --user get-property org.freedesktop.Notifications /org/freedesktop/Notifications org.freedesktop.Notifications Inhibited 2>&1)"
    echo "### dnd $1 kde: $(grep -A3 -E '^\[(DoNotDisturb|Applications\]\[thunderbird)' "$HOME/.config/plasmanotifyrc" 2>/dev/null | tr '\n' ' ')"
}
case "$1" in
  prepara) systemctl --user daemon-reload; systemctl --user restart sofios-nondisturbare; sleep 6; stato prima
    printf '{"adesso": true, "persone": [{"nome": "Mario Rossi", "si": true}], "applicazioni": [{"id": "thunderbird", "nome": "Posta", "si": true}]}' > "$C/non-disturbare.json"
    sleep 8; stato acceso ;;
  primo) (sleep 4; notify-send -a Prova "Sconosciuto" "Questo NON deve comparire") & ;;
  secondo) (sleep 4; notify-send -a Prova "Mario Rossi" "Ciao, questo deve comparire") & ;;
  diario) stato dopo
    R="type='method_call',interface='org.freedesktop.Notifications',member='Notify'"
    dbus-monitor --session "$R" >/tmp/m1 2>/tmp/m1e & A=$!
    sleep 2; notify-send -a Prova "Mario Rossi" "seconda prova"; echo "### dnd notify-send esito=$?"; sleep 4
    echo "### dnd monitor byte=$(wc -c </tmp/m1) errori=$(head -c 200 /tmp/m1e)"
    head -20 /tmp/m1 | sed 's/^/### dnd riga /'; kill $A
     journalctl --user -u sofios-nondisturbare --no-pager -n 25 | sed 's/^/### dnd diario /'
    echo "### dnd processi: $(pgrep -af 'busctl|disturbare' | tr '\n' ';')" ;;
  spegni) echo '{}' > "$C/non-disturbare.json"; sleep 8; stato spento
    ;;
esac
