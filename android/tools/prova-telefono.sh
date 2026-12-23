#!/usr/bin/env bash
# Schermate vere di SofiOS su un telefono simulato: riusa il primo avvio della prova tablet.
set -u
T=$(mktemp)
sed -n '/^scrivi "== A\./q;p' android/tools/prova-emulatore.sh > "$T"
cat >> "$T" <<'EOS'
adb shell input keyevent KEYCODE_HOME; sleep 8
foto T1-iniziale
tocca_testo "Luma"; sleep 3; foto T2-luma
adb shell input keyevent KEYCODE_BACK; sleep 2; adb shell input keyevent KEYCODE_HOME; sleep 2
tocca_testo "Note"; sleep 4; foto T3-note
adb shell input keyevent KEYCODE_BACK; sleep 2; adb shell input keyevent KEYCODE_HOME; sleep 2
tocca_testo "Impostazioni"; sleep 4; foto T4-impostazioni
EOS
bash "$T" "$@"
