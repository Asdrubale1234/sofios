#!/bin/sh
# Prova nella macchina virtuale di «Non disturbare». Si lancia a passi: $1 = prepara | primo | secondo | spegni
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
  spegni) echo '{}' > "$C/non-disturbare.json"; sleep 8; stato spento
    journalctl --user -u sofios-nondisturbare --no-pager -n 15 ;;
esac
