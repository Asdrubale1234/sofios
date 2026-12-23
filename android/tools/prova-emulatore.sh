#!/usr/bin/env bash
# Prova vera di SofiOS su un tablet simulato (Pixel Tablet, Android 14).
# Installa l'app, la imposta come schermata iniziale e scatta schermate reali.
# Uso: prova-emulatore.sh <apk-sofios> <apk-finto-fully> <cartella-uscita>
set -u
APK="$1"; FINTO="$2"; OUT="$3"; FIXTURE="${4:-}"; PKG=it.sofilabs.sofios
mkdir -p "$OUT"; LOG="$OUT/registro.txt"; : > "$LOG"
scrivi() { echo "$*" | tee -a "$LOG"; }
foto_subito() { adb exec-out screencap -p > "$OUT/$1.png"; scrivi "foto: $1.png"; }
foto() { sleep 3; adb exec-out screencap -p > "$OUT/$1.png"; scrivi "foto: $1.png"; }
# Aspetta (al massimo 40 secondi) che l'app in primo piano contenga il testo dato
aspetta_primo_piano() {
  for _ in $(seq 1 20); do in_primo_piano | grep -q "$1" && return 0; sleep 2; done
  return 1
}
in_primo_piano() {
  adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity' | sed 's/^ *//'
}
aspetta_avvio() {
  adb wait-for-device
  for _ in $(seq 1 120); do
    [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
    sleep 2
  done
  sleep 15
  adb shell input keyevent 82 >/dev/null 2>&1   # sblocca lo schermo
}
# Scrive "sinistra alto destra basso" dell'elemento con quel testo o descrizione
limiti_di() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null
  adb pull /sdcard/ui.xml "$OUT/ui.xml" >/dev/null
  python3 - "$OUT/ui.xml" "$1" <<'EOF2'
import re, sys
import html
xml = html.unescape(open(sys.argv[1], encoding="utf-8").read())
for n in re.finditer(r'<node [^>]*>', xml):
    t = n.group(0)
    if f'text="{sys.argv[2]}"' in t or f'content-desc="{sys.argv[2]}"' in t:
        print(*re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', t).groups()); break
EOF2
  rm -f "$OUT/ui.xml"
}
# Trascina il cursore con quel nome fino all'80% della sua lunghezza
trascina_cursore() {
  b=$(limiti_di "$1")
  if [ -z "$b" ]; then scrivi "ERRORE: non trovo il cursore «$1»"; return 1; fi
  set -- $b
  y=$(( ($2 + $4) / 2 )); x1=$(( $1 + 10 )); x2=$(( $1 + ($3 - $1) * 8 / 10 ))
  scrivi "trascino il cursore da $x1 a $x2 (altezza $y)"
  adb shell input swipe $x1 $y $x2 $y 400
}
# Come tocca_testo, ma sceglie l'ULTIMO elemento che corrisponde (quello più in alto sullo schermo, es. il pannello)
tocca_ultimo() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null
  adb pull /sdcard/ui.xml "$OUT/ui.xml" >/dev/null
  xy=$(python3 - "$OUT/ui.xml" "$1" <<'EOF3'
import re, sys
import html
xml = html.unescape(open(sys.argv[1], encoding="utf-8").read())
r = None
for n in re.finditer(r'<node [^>]*>', xml):
    t = n.group(0)
    if f'text="{sys.argv[2]}"' in t or f'content-desc="{sys.argv[2]}"' in t:
        a, b, c, d = map(int, re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', t).groups())
        r = ((a + c) // 2, (b + d) // 2)
if r: print(*r)
EOF3
)
  rm -f "$OUT/ui.xml"
  if [ -z "$xy" ]; then scrivi "ERRORE: non trovo «$1» sullo schermo"; return 1; fi
  scrivi "tocco «$1» (ultimo) in $xy"; adb shell input tap $xy
}
# Testo mostrato dall'elemento con quella descrizione
testo_di() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null
  adb pull /sdcard/ui.xml "$OUT/ui.xml" >/dev/null
  python3 - "$OUT/ui.xml" "$1" <<'EOF4'
import re, sys, html
xml = html.unescape(open(sys.argv[1], encoding="utf-8").read())
for n in re.finditer(r'<node [^>]*>', xml):
    t = n.group(0)
    if f'content-desc="{sys.argv[2]}"' in t:
        m = re.search(r' text="([^"]*)"', t); print(m.group(1) if m else ""); break
EOF4
  rm -f "$OUT/ui.xml"
}
# Aspetta (al massimo N secondi) che sullo schermo compaia un elemento con quel testo o descrizione
attendi() {
  for _ in $(seq 1 $(( $2 / 3 + 1 ))); do [ -n "$(limiti_di "$1")" ] && return 0; sleep 3; done
  return 1
}
# Una voce della Cassaforte, anche col segno «⚠ » davanti (password debole)
c_e_voce() { [ -n "$(limiti_di "$1")" ] || [ -n "$(limiti_di "⚠ $1")" ]; }
# Tocca l'elemento che mostra il testo dato (legge la schermata vera, niente coordinate a caso)
tocca_testo() { tocca_con_durata "$1" 0; }
tocca_a_lungo() { tocca_con_durata "$1" 1200; }
tocca_con_durata() {
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null
  adb pull /sdcard/ui.xml "$OUT/ui.xml" >/dev/null
  xy=$(python3 - "$OUT/ui.xml" "$1" <<'EOF'
import re, sys
import html
xml = html.unescape(open(sys.argv[1], encoding="utf-8").read())
for n in re.finditer(r'<node [^>]*>', xml):
    t = n.group(0)
    if f'text="{sys.argv[2]}"' in t or f'content-desc="{sys.argv[2]}"' in t:
        a, b, c, d = map(int, re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', t).groups())
        print((a + c) // 2, (b + d) // 2); break
EOF
)
  rm -f "$OUT/ui.xml"
  if [ -z "$xy" ]; then scrivi "ERRORE: non trovo «$1» sullo schermo"; return 1; fi
  if [ "$2" = 0 ]; then scrivi "tocco «$1» in $xy"; adb shell input tap $xy
  else scrivi "tocco lungo «$1» in $xy"; adb shell input swipe $xy $xy $2; fi
}

scrivi "== Dispositivo"
scrivi "modello: $(adb shell getprop ro.product.model | tr -d '\r')"
scrivi "Android: $(adb shell getprop ro.build.version.release | tr -d '\r') (API $(adb shell getprop ro.build.version.sdk | tr -d '\r'))"
scrivi "schermo: $(adb shell wm size | tr -d '\r')"

# Nel simulato spengo il lanciatore di Google (non serve e rallenta la prova)
adb shell pm disable-user --user 0 com.google.android.apps.nexuslauncher 2>&1 | tee -a "$LOG"
scrivi "== Installazione (SofiOS e un FINTO Fully, solo per la prova)"
adb install -r "$APK" 2>&1 | tee -a "$LOG"
adb install -r "$FINTO" 2>&1 | tee -a "$LOG"

adb shell appops set $PKG MANAGE_EXTERNAL_STORAGE allow   # accesso ai file: la Cartella SofiOS sta nella memoria del tablet
scrivi "== Imposto SofiOS come schermata iniziale"
adb shell cmd role add-role-holder android.app.role.HOME $PKG 2>&1 | tee -a "$LOG"
scrivi "schermata iniziale scelta: $(adb shell cmd role get-role-holders android.app.role.HOME | tr -d '\r')"

# primo avvio, passo 0: tre pagine di benvenuto
sleep 6
if attendi "Benvenuto in SofiOS" 15; then
  foto_subito A000-benvenuto-1
  tocca_testo "Avanti"; sleep 2
  foto_subito A000b-benvenuto-2
  tocca_testo "Avanti"; sleep 2
  foto_subito A000c-benvenuto-3
  tocca_testo "Inizia"; sleep 2
else
  scrivi "ATTENZIONE: le pagine di benvenuto del primo avvio non sono comparse"
fi
# primo avvio: SofiOS chiede scuro o chiaro (con l'anteprima degli sfondi)
sleep 6
if attendi "Che aspetto preferisci?" 15; then
  foto_subito A00-scelta-scuro-chiaro
  tocca_testo "Scuro"; sleep 2
else
  scrivi "ATTENZIONE: la scelta scuro/chiaro del primo avvio non è comparsa"
fi

# primo avvio, passo 2: assistenti online (facoltativo, scelta multipla)
if attendi "Assistenti online" 15; then
  foto_subito A01-scelta-assistenti
  tocca_testo "Perplexity"; sleep 1
  foto_subito A02-assistente-scelto
  tocca_testo "Continua"; sleep 2
else
  scrivi "ATTENZIONE: la scelta degli assistenti online del primo avvio non è comparsa"
fi

scrivi "== A. Prima di toccare Casa: SofiOS non apre niente da solo"
sleep 8
in_primo_piano | grep -q "$PKG" || adb shell input keyevent KEYCODE_HOME
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: SofiOS non è in primo piano"
sleep 6
scrivi "in primo piano: $(in_primo_piano)"
in_primo_piano | grep -q "$PKG/.MainActivity" || scrivi "ATTENZIONE: Fully si è aperto da solo senza che nessuno toccasse Casa"
foto A-prima-di-toccare-casa

scrivi "== A2. Tocco Casa: si apre Fully (e da ora parte sempre da solo)"
tocca_testo "Casa"
aspetta_primo_piano "de.ozerov.fully" || scrivi "ATTENZIONE: Casa non si è aperta"
foto A2-casa-aperta

scrivi "== B. Chiudo Casa (tasto Indietro): sotto trovo SofiOS, con il puntino verde"
adb shell input keyevent KEYCODE_BACK
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: SofiOS non è tornato in primo piano"
sleep 2
scrivi "in primo piano: $(in_primo_piano)"
foto B-schermata-iniziale

scrivi "== B2. Luma: un tocco fa comparire la X (e apre la casella); la X la toglie, l'icona nella barra la rimette"
[ -z "$(limiti_di "Nascondi Luma")" ] || scrivi "ATTENZIONE: la X di Luma è visibile senza toccarla"
tocca_testo "Luma"; sleep 1
attendi "Nascondi Luma" 10 || scrivi "ATTENZIONE: la X non è comparsa dopo il tocco su Luma"
foto_subito B2-sofi-con-x
tocca_testo "Nascondi Luma"; sleep 1
foto_subito B3-sofi-tolta
tocca_testo "Mostra o nascondi Luma"; sleep 1
foto B5-sofi-rimessa

scrivi "== C. Tasto Home non riapre Casa"
adb shell input keyevent KEYCODE_HOME; sleep 3
scrivi "in primo piano: $(in_primo_piano)"
foto C-tasto-home

scrivi "== M. Migrazione: una nota della versione 0.1 deve finire nella Cartella SofiOS comune"
adb shell "run-as $PKG sh -c 'mkdir -p files/Note; echo Nota-della-versione-0-1 > files/Note/nota-vecchia.txt'"
# la copia si fa una volta sola: chiudo l'app e tolgo il segno «già fatta», come in un vero aggiornamento
adb shell "run-as $PKG sed -i '/migrato:/d' shared_prefs/sofios.xml"
adb shell am force-stop $PKG; sleep 1
adb shell input keyevent KEYCODE_HOME; sleep 4
tocca_testo "Note"; sleep 3
adb shell ls /sdcard/SofiOS/Note | grep -q nota-vecchia.txt && scrivi "migrazione: la nota vecchia è nella Cartella SofiOS (e l'originale è rimasto)" || scrivi "ATTENZIONE: la nota della versione 0.1 non è stata copiata"
adb shell "run-as $PKG ls files/Note" | grep -q nota-vecchia.txt || scrivi "ATTENZIONE: la nota originale è sparita"
foto_subito M1-nota-migrata
adb shell input keyevent KEYCODE_HOME; sleep 3
adb shell rm -f /sdcard/SofiOS/Note/nota-vecchia.txt

scrivi "== N. Note: scrivo, seconda nota, chiudo e riapro, elimino"
contenuto_note() { adb shell 'for f in /sdcard/SofiOS/Note/*.txt; do echo "$f: $(cat $f)"; done' 2>&1 | tr -d '\r' | tee -a "$LOG"; }
tocca_testo "Note"; sleep 3
foto N1-note-vuota
# dove va la scrittura appena aperte le Note? (serve a capire se il campo è già pronto)
adb shell uiautomator dump /sdcard/ui.xml >/dev/null
scrivi "elemento attivo all'apertura delle Note: $(adb shell cat /sdcard/ui.xml | grep -o '<node [^>]*focused="true"[^>]*>' | grep -oE '(class|text)="[^"]*"' | tr '\n' ' ')"
tocca_testo "Scrivi qui la tua nota…"; sleep 4   # come farebbe una persona: tocco il foglio e scrivo
adb shell input text "Spesa%sdel%ssabato"; sleep 2
foto_subito N2-prima-nota
scrivi "file sul tablet dopo la prima nota:"; contenuto_note
tocca_testo "Nuova nota"; sleep 2
adb shell input text "Chiamare%sLuca"; sleep 2
foto_subito N3-due-note
scrivi "file sul tablet dopo la seconda nota:"; contenuto_note
adb shell am force-stop $PKG; sleep 1
adb shell input keyevent KEYCODE_HOME; sleep 4
tocca_testo "Note"; sleep 3
foto N4-dopo-chiusura-e-riapertura
tocca_testo "Spesa del sabato"; sleep 2
foto_subito N5-riaperta-la-prima-nota
tocca_testo "Elimina nota"; sleep 2
foto_subito N6-conferma-eliminazione
tocca_testo "Sì"; sleep 2
foto_subito N7-dopo-eliminazione
scrivi "file sul tablet dopo l'eliminazione:"; contenuto_note
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: dalle Note il tasto Home non torna a SofiOS"

if [ "${SOLO:-}" = note ]; then scrivi "== prova breve: mi fermo dopo le Note"; exit 0; fi

scrivi "== N2. Due versioni di una nota (la sincronizzazione lascia una copia «sync-conflict»)"
NOTA=$(adb shell ls /sdcard/SofiOS/Note | tr -d '\r' | grep -E '^nota-[0-9-]+\.txt$' | head -1)
adb shell "echo 'Versione arrivata da un altro dispositivo' > /sdcard/SofiOS/Note/${NOTA%.txt}.sync-conflict-20261124-101500-ABCDEFG.txt"
tocca_testo "Note"; sleep 3
attendi "Due versioni" 15 || scrivi "ATTENZIONE: non compare l'avviso «due versioni»"
foto_subito N8-due-versioni
[ -n "$(limiti_di "Tieni tutte e due")" ] || scrivi "ATTENZIONE: manca il pulsante «Tieni tutte e due»"
tocca_testo "Tieni tutte e due"; sleep 2
foto_subito N9-tenute-tutte-e-due
scrivi "note dopo «Tieni tutte e due»:"; contenuto_note
adb shell ls -a /sdcard/SofiOS/Note | tr -d '\r' | grep -q "sync-conflict" && scrivi "ATTENZIONE: la copia in conflitto è ancora nella cartella"
adb shell input keyevent KEYCODE_HOME; sleep 3

scrivi "== P. Pannello SofiOS (si apre dalla barra in alto)"
adb shell appops set $PKG WRITE_SETTINGS allow
adb shell settings put system screen_brightness 40
tocca_testo "Barra SofiOS"; sleep 2
foto_subito P1-pannello
trascina_cursore "Cursore Luminosità"; sleep 1
scrivi "luminosità dopo il cursore: $(adb shell settings get system screen_brightness | tr -d '\r') (prima: 40)"
[ "$(adb shell settings get system screen_brightness | tr -d '\r')" -gt 100 ] || scrivi "ATTENZIONE: la luminosità non è cambiata"
trascina_cursore "Cursore Volume"; sleep 1
foto_subito P2-pannello-dopo-cursori
adb shell input keyevent KEYCODE_BACK; sleep 1
tocca_testo "Barra SofiOS"; sleep 1
tocca_ultimo "File"; sleep 3
foto_subito P3-file-dal-pannello
scrivi "in primo piano: $(in_primo_piano)"
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

scrivi "== I. Impostazioni nostre"
tocca_testo "Impostazioni"; sleep 3
foto I1-impostazioni-schermo
tocca_testo "Suono"; sleep 2
foto_subito I2-suono
tocca_testo "Batteria"; sleep 2
foto_subito I3-batteria
tocca_testo "Spazio"; sleep 2
foto_subito I4-spazio
tocca_testo "Dispositivi"; sleep 3
foto_subito I4b-dispositivi
tocca_testo "App"; sleep 3
foto_subito I5-app
# Dock: «Metti nel Dock» dalla pagina App, l'icona compare; pressione lunga → «Togli dal Dock»
tocca_testo "Fully (FINTO, solo prova)"; sleep 2
foto_subito I5b-app-opzioni
tocca_testo "Metti nel Dock"; sleep 2
adb shell input keyevent 3; sleep 3
foto_subito D1-dock-con-app
[ -n "$(limiti_di "Fully (FINTO, solo prova)")" ] || scrivi "ATTENZIONE: l'app messa nel Dock non compare"
tocca_a_lungo "Fully (FINTO, solo prova)"; sleep 2
foto_subito D2-togli-dal-dock
tocca_testo "Togli dal Dock"; sleep 2
[ -z "$(limiti_di "Fully (FINTO, solo prova)")" ] || scrivi "ATTENZIONE: l'app è ancora nel Dock dopo la pressione lunga"
foto_subito D3-dock-senza-app
tocca_testo "Impostazioni"; sleep 3
tocca_testo "App"; sleep 3
tocca_testo "Informazioni"; sleep 2
foto_subito I6-informazioni
tocca_testo "Altre impostazioni"; sleep 2
foto_subito I7-altre
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

scrivi "== F. File: la Cartella SofiOS"
tocca_testo "File"; sleep 3
scrivi "cartelle viste nell'app File: (Note e Password devono mancare)"
foto F1-file-vuota
adb shell input keyevent KEYCODE_HOME; sleep 2
CART=/sdcard/SofiOS
adb shell "echo 'Ciao dal Mac di Luca' > $CART/prova.txt; mkdir -p $CART/Documenti"
scrivi "creato un file di prova e una cartella con adb"
tocca_testo "File"; sleep 3
foto_subito F2-file-con-prova
tocca_testo "📄  prova.txt"; sleep 2
foto_subito F3-file-aperto
tocca_testo "Chiudi"; sleep 1
tocca_testo "Nuova cartella"; sleep 1
adb shell input text "Archivio"; sleep 1
tocca_testo "Crea"; sleep 2
foto_subito F4-nuova-cartella
scrivi "cartella sul tablet: $(adb shell ls $CART | tr '\r\n' '  ')"
tocca_a_lungo "📄  prova.txt"; sleep 1
tocca_testo "Elimina"; sleep 1
foto_subito F5-conferma-eliminazione
tocca_testo "Sì"; sleep 2
foto_subito F6-dopo-eliminazione
scrivi "cartella dopo eliminazione: $(adb shell ls $CART | tr '\r\n' '  ')"
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

scrivi "== S. Luma: la casella dei comandi"
adb shell appops set $PKG WRITE_SETTINGS allow
CART=/sdcard/SofiOS
risposta_sofi() { testo_di "Risposta di Luma"; }
comando() {  # scrive un comando nella casella di Luma e preme Invio
  adb shell input text "$1"; sleep 1; adb shell input keyevent KEYCODE_ENTER; sleep 2
}
apri_sofi() { tocca_testo "Luma"; attendi "Casella di Luma" 15 || scrivi "ATTENZIONE: la casella di Luma non si è aperta"; sleep 1; }
apri_sofi
foto_subito S1-casella-aperta
comando "aiuto"
foto_subito S2-aiuto
comando "volume%sal%s40"
VOL=$(adb shell cmd media_session volume --stream 3 --get 2>&1 | tr -d '\r')
scrivi "volume dopo «volume al 40»: $VOL"
python3 - "$VOL" <<'EOF5' || scrivi "ATTENZIONE: il volume non è al 40%"
import re, sys
m = re.search(r"volume is (\d+) in range \[(\d+)\.\.(\d+)\]", sys.argv[1])
if not m: sys.exit(2)
v, lo, hi = map(int, m.groups())
atteso = round(hi * 0.4)
sys.exit(0 if abs(v - atteso) <= 1 else 1)
EOF5
comando "luminosita%s70"
LUM=$(adb shell settings get system screen_brightness | tr -d '\r')
scrivi "luminosità dopo «luminosità 70»: $LUM (attesa 178)"
[ "$LUM" -ge 175 ] && [ "$LUM" -le 181 ] || scrivi "ATTENZIONE: la luminosità non è al 70%"
comando "metti%sil%stema%schiaro"
scrivi "Luma dice: $(risposta_sofi)"
foto_subito S3-tema
# giro in tema chiaro: schermata iniziale, Note, Impostazioni (la casella si chiude da sola quando il tema cambia)
sleep 3; foto T1-casa-tema-chiaro
# diagnosi del riquadro chiaro dietro Luma: senza Luma lo sfondo è uniforme?
tocca_testo "Mostra o nascondi Luma"; sleep 2; foto_subito T1c-tema-chiaro-senza-luma
tocca_testo "Mostra o nascondi Luma"; sleep 2
tocca_testo "Barra SofiOS"; sleep 2; foto_subito T1b-pannello-tema-chiaro
tocca_testo "Barra SofiOS"; sleep 1
tocca_testo "Note"; sleep 3; foto T2-note-tema-chiaro
adb shell input keyevent 3; sleep 2
tocca_testo "Impostazioni"; sleep 3; foto T3-impostazioni-tema-chiaro
adb shell input keyevent 3; sleep 2
tocca_testo "File"; sleep 3; foto T3b-file-tema-chiaro
adb shell input keyevent 3; sleep 2
tocca_testo "Cassaforte"; sleep 3; foto T4-cassaforte-tema-chiaro
adb shell input keyevent 3; sleep 2
apri_sofi
foto_subito T4b-casella-tema-chiaro
comando "metti%sil%stema%sscuro"
scrivi "Luma dice: $(risposta_sofi)"
sleep 3; foto T5-casa-tornata-scura
apri_sofi
# novità: il comando «novità» mostra la schermata, «Ho capito» la chiude
comando "novita"
if attendi "Ho capito" 15; then
  foto_subito S3b-novita
  tocca_testo "Ho capito"; sleep 2
else
  scrivi "ATTENZIONE: la schermata delle novità non è comparsa"
fi
apri_sofi
comando "cosa%sfa%squesto"
scrivi "Luma dice: $(risposta_sofi)"
adb shell "echo 'Ciao, questa e una fattura di prova' > $CART/fattura-prova.txt"
comando "cerca%sfattura"
attendi "📄  fattura-prova.txt" 20 || scrivi "ATTENZIONE: Luma non ha trovato il file"
foto_subito S4-trovato-il-file
tocca_testo "📄  fattura-prova.txt"; sleep 3
foto_subito S5-file-aperto
scrivi "in primo piano: $(in_primo_piano)"
tocca_ultimo "Chiudi"; sleep 1
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

apri_sofi
comando "apri%snote"
aspetta_primo_piano "NoteActivity" && scrivi "«apri note»: si è aperta l'app Note" || scrivi "ATTENZIONE: «apri note» non ha aperto le Note"
foto_subito S6-apri-note
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

# chiudere un programma in secondo piano
adb shell am start -n de.ozerov.fully/.FintoFully >/dev/null; sleep 2
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"
scrivi "processo del finto Fully prima di «chiudi»: $(adb shell pidof de.ozerov.fully | tr -d '\r')"
apri_sofi
comando "chiudi%sfully"
sleep 3
scrivi "Luma dice: $(risposta_sofi)"
PID=$(adb shell pidof de.ozerov.fully | tr -d '\r')
if [ -z "$PID" ]; then scrivi "«chiudi fully»: il programma è stato chiuso"
else
  scrivi "NOTA: Android non ha chiuso il programma (processo $PID). Controllo cosa dice il sistema:"
  adb shell dumpsys activity processes | grep -B1 -A4 "ProcessRecord.*de.ozerov.fully" | head -14 | tee -a "$LOG"
  adb shell am kill de.ozerov.fully; sleep 2
  scrivi "dopo il comando «am kill» del sistema il processo è: '$(adb shell pidof de.ozerov.fully | tr -d '\r')' (vuoto = chiuso)"
fi
foto_subito S7-chiudi

# disinstallare e installare chiedono sempre conferma
comando "disinstalla%sfully"
foto_subito S8-conferma-disinstalla
scrivi "Luma dice: $(risposta_sofi)"
tocca_ultimo "No"; sleep 1
scrivi "Luma dice dopo «No»: $(risposta_sofi)"
adb shell pm list packages | grep -q de.ozerov.fully && scrivi "il finto Fully è ancora installato (giusto)" || scrivi "ATTENZIONE: il finto Fully è sparito senza conferma"
comando "installa%sgimp"
scrivi "Luma dice: $(risposta_sofi)"
foto_subito S9-conferma-installa
tocca_ultimo "No"; sleep 1
adb shell input keyevent KEYCODE_BACK; sleep 1

# assistenti online
adb shell input keyevent KEYCODE_HOME; sleep 2
tocca_testo "Impostazioni"; sleep 3
tocca_testo "Assistenti online"; sleep 2
foto_subito S10-assistenti
tocca_testo "Claude"; sleep 1
tocca_testo "Gemini"; sleep 1
foto_subito S11-assistenti-scelti
adb shell input keyevent KEYCODE_HOME; sleep 3
tocca_testo "Barra SofiOS"; sleep 2
foto_subito S12-pannello-con-assistenti
limiti_di "Claude" > /dev/null; [ -n "$(limiti_di "Claude")" ] || scrivi "ATTENZIONE: Claude non compare nel pannello"
adb shell input keyevent KEYCODE_BACK; sleep 1
apri_sofi
comando "apri%sclaude"
sleep 3
scrivi "dopo «apri claude» in primo piano: $(in_primo_piano)"
in_primo_piano | grep -q "$PKG/.MainActivity" && scrivi "ATTENZIONE: «apri claude» non ha aperto il browser"
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"

scrivi "== C. Cassaforte Password (formato del computer)"
adb logcat -c
tocca_testo "Cassaforte"; sleep 3
foto C1-crea-cassaforte
tocca_testo "Password principale"; adb shell input text "prova-android-1"; sleep 1
tocca_testo "Ripeti la password principale"; adb shell input text "prova-android-1"; sleep 1
foto_subito C1b-password-scritte
T0=$(date +%s.%N)
tocca_ultimo "Crea cassaforte"
attendi "Nuova password" 90 || scrivi "ATTENZIONE: la cassaforte non si è aperta"
scrivi "TEMPO creazione di una cassaforte nuova (Argon2d 32 MiB, 4 passaggi): circa $(python3 -c "import time; print(round(time.time()-$T0-3,1))") secondi, controllo ogni 3 s (simulatore, non è il T40HD)"
foto C2-cassaforte-vuota
scrivi "--- errori di Android durante la creazione (se ce ne sono):"
adb logcat -d -b crash 2>&1 | head -60 | tee -a "$LOG"
adb logcat -d -s AndroidRuntime:E System.err:W 2>&1 | head -60 | tee -a "$LOG"
tocca_testo "Nuova password"; sleep 2
tocca_ultimo "Nome"; adb shell input text "Posta"
tocca_ultimo "Utente"; adb shell input text "luca"
tocca_ultimo "Sito"; adb shell input text "mail.sofilabs.it"
tocca_ultimo "Note"; adb shell input text "Prova%sdi%snota"
foto_subito C3-nuova-password
tocca_ultimo "Salva"; sleep 3
foto_subito C4-voce-salvata
tocca_ultimo "Mostra"; sleep 1
PWUI=$(testo_di "Valore password")
scrivi "password mostrata dall'app: lunga ${#PWUI} caratteri"
foto_subito C5-password-mostrata
printf 'Posta\tluca\t%s\tmail.sofilabs.it\tProva di nota\n' "$PWUI" > "$OUT/cassaforte-attese.tsv"
tocca_ultimo "Blocca"; sleep 2
foto_subito C6-bloccata
tocca_testo "Password principale"; adb shell input text "sbagliata-1"; adb shell input keyevent KEYCODE_ENTER
attendi "Password sbagliata." 60 || scrivi "ATTENZIONE: non è comparso l'avviso di password sbagliata"
foto_subito C7-password-sbagliata
tocca_testo "Password principale"
adb shell input keyevent KEYCODE_MOVE_END
for _ in $(seq 1 20); do adb shell input keyevent KEYCODE_DEL; done
adb shell input text "prova-android-1"; T0=$(date +%s.%N); adb shell input keyevent KEYCODE_ENTER
attendi "Nuova password" 90 || scrivi "ATTENZIONE: non si è sbloccata con la password giusta"
scrivi "TEMPO sblocco della cassaforte fatta dal tablet: circa $(python3 -c "import time; print(round(time.time()-$T0-3,1))") secondi (simulatore)"
foto C8-sbloccata-di-nuovo
adb exec-out cat /sdcard/SofiOS/Password/cassaforte.kdbx > "$OUT/cassaforte-da-android.kdbx"
scrivi "file della cassaforte fatto da Android: $(wc -c < "$OUT/cassaforte-da-android.kdbx") byte"
adb shell input keyevent KEYCODE_HOME; sleep 3
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: Home non torna a SofiOS"
if [ -n "$FIXTURE" ] && [ -f "$FIXTURE" ]; then
  scrivi "-- cassaforte fatta dal programma del computer, aperta su Android"
  adb shell am force-stop $PKG; sleep 1
  adb push "$FIXTURE" /sdcard/SofiOS/Password/cassaforte.kdbx >/dev/null; adb shell rm -f /sdcard/SofiOS/Password/cassaforte.kdbx.bak
  adb shell input keyevent KEYCODE_HOME; sleep 4
  tocca_testo "Cassaforte"; sleep 3
  tocca_testo "Password principale"; adb shell input text "pc-password-1"; T0=$(date +%s.%N); adb shell input keyevent KEYCODE_ENTER
  attendi "Sito di prova" 120 || scrivi "ATTENZIONE: la cassaforte del computer non si è aperta"
  scrivi "TEMPO sblocco di una cassaforte fatta dal PC con le impostazioni di prima (Argon2d 64 MiB, 14 passaggi): circa $(python3 -c "import time; print(round(time.time()-$T0-3,1))") secondi (simulatore)"
  foto C9-cassaforte-del-computer
  tocca_testo "Sito di prova"; sleep 2
  foto_subito C10-voce-del-computer
  adb shell input keyevent KEYCODE_HOME; sleep 3
fi


FX=$(dirname "${FIXTURE:-/nonesiste/x}")
if [ -f "$FX/unione-A.kdbx" ] && [ -f "$FX/unione-B.kdbx" ]; then
  scrivi "-- unione: la cassaforte A è quella in uso, la B è arrivata da un altro dispositivo come copia in conflitto"
  adb shell am force-stop $PKG; sleep 1
  adb push "$FX/unione-A.kdbx" /sdcard/SofiOS/Password/cassaforte.kdbx >/dev/null
  adb push "$FX/unione-B.kdbx" /sdcard/SofiOS/Password/cassaforte.sync-conflict-20261124-101500-ABCDEFG.kdbx >/dev/null
  adb shell rm -f /sdcard/SofiOS/Password/cassaforte.kdbx.bak
  adb shell input keyevent KEYCODE_HOME; sleep 4
  tocca_testo "Cassaforte"; sleep 3
  tocca_testo "Password principale"; adb shell input text "provaprova"; adb shell input keyevent KEYCODE_ENTER
  attendi "⚠ SoloB" 150 || c_e_voce SoloB || scrivi "ATTENZIONE: l'unione non ha portato la voce dell'altro dispositivo (SoloB)"
  foto C11-unione-dei-due-dispositivi
  for v in SoloA SoloB ContoNuovo Posta; do c_e_voce "$v" || scrivi "ATTENZIONE: nella cassaforte unita manca «$v»"; done
  ! c_e_voce "DaCancellare" || scrivi "ATTENZIONE: «DaCancellare» è tornata, ma era stata eliminata"
  scrivi "cartella Password dopo l'unione: $(adb shell ls -a /sdcard/SofiOS/Password | tr '\r\n' '  ')"
  adb shell ls /sdcard/SofiOS/Password | grep -q "sync-conflict" && scrivi "ATTENZIONE: la copia in conflitto è ancora lì"
  adb shell input keyevent KEYCODE_HOME; sleep 3
fi

scrivi "== D. Tocco su Impostazioni e ritorno"
tocca_testo "Impostazioni"; sleep 3
scrivi "in primo piano: $(in_primo_piano)"
tocca_testo "Altre impostazioni"; sleep 2
tocca_testo "Tutte le impostazioni di Android"; sleep 3
scrivi "in primo piano: $(in_primo_piano)"
foto D-impostazioni-di-android
adb shell input keyevent KEYCODE_HOME; sleep 3
scrivi "dopo Home: $(in_primo_piano)"

scrivi "== E. Riavvio del tablet: Casa deve riaprirsi da sola"
adb reboot
aspetta_avvio
scrivi "schermata iniziale scelta dopo il riavvio: $(adb shell cmd role get-role-holders android.app.role.HOME | tr -d '\r')"
aspetta_primo_piano "de.ozerov.fully" || scrivi "ATTENZIONE: Casa non si è aperta"
scrivi "in primo piano: $(in_primo_piano)"
foto E-dopo-riavvio-casa

scrivi "== F. Chiudo Casa dopo il riavvio: sotto trovo SofiOS"
adb shell input keyevent KEYCODE_BACK
aspetta_primo_piano "$PKG/.MainActivity" || scrivi "ATTENZIONE: SofiOS non è tornato in primo piano"
sleep 2
scrivi "in primo piano: $(in_primo_piano)"
foto F-dopo-riavvio-schermata-iniziale
if [ -n "$(limiti_di "Più tardi")" ]; then
  scrivi "dopo il riavvio il simulatore ha perso il permesso ai file (su un tablet vero resta): l'app lo ha chiesto una volta sola, tocco «Più tardi»"
  tocca_testo "Più tardi"; sleep 1
fi
adb shell appops set $PKG MANAGE_EXTERNAL_STORAGE allow

scrivi "== G. Tengo premuto su Casa: Fully non deve più partire da solo"
tocca_a_lungo "Casa"; sleep 1
foto_subito G-puntino-spento
adb reboot
aspetta_avvio
sleep 10
scrivi "in primo piano dopo il riavvio: $(in_primo_piano)"
in_primo_piano | grep -q "$PKG/.MainActivity" || scrivi "ATTENZIONE: dopo il riavvio Fully è partito anche se l'avevo spento"
foto G2-dopo-riavvio-senza-casa

ok=1
grep -q ATTENZIONE "$LOG" && ok=0
grep -q ERRORE "$LOG" && ok=0
in_primo_piano | grep -q "$PKG/.MainActivity" || ok=0
if [ $ok = 1 ]; then scrivi "ESITO FINALE: OK"; else scrivi "ESITO FINALE: NON OK"; fi
# (nuova esecuzione: la precedente non ha potuto scaricare una libreria di compilazione)
