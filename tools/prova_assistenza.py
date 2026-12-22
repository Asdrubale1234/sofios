#!/usr/bin/python3
"""Prove di «Prova a risolvere» con programmi finti e cartelle finte. Dalla radice: python3 tools/prova_assistenza.py
Con FOTO=cartella salva anche le schermate della finestra (serve PyQt6)."""
import os, shutil, sys, tempfile, time

T = tempfile.mkdtemp(prefix="prova-assistenza-")
B = os.path.abspath("live/config/includes.chroot_after_packages/usr/local")
os.makedirs(T + "/bin")
os.environ.update(SOFIOS_LIB=B + "/lib/sofios", HOME=T, XDG_DATA_HOME=T + "/dati", XDG_CACHE_HOME=T + "/cache",
                  PATH=T + "/bin", QT_QPA_PLATFORM="offscreen")
sys.path.insert(0, B + "/lib/sofios")
import risolvi as R

esiti = []
def esito(nome, ok): esiti.append(ok); print("OK    " if ok else "ERRORE", nome, flush=True)
def finto(nome, corpo):
    with open(T + "/bin/" + nome, "w") as f: f.write("#!/bin/sh\nPATH=/usr/bin:/bin\nS=%s\n%s\n" % (T, corpo))
    os.chmod(T + "/bin/" + nome, 0o755)

esito("senza programmi non si rompe", not R.internet(0)[0] and not R.audio()[0] and not R.stampante()[0])

finto("nmcli", '''case "$*" in
 "-v") echo 1 ;;
 "networking connectivity check") [ -f $S/wifi ] && echo full || echo none ;;
 "radio wifi") [ -f $S/wifi ] && echo enabled || echo disabled ;;
 "radio wifi on") touch $S/wifi ;;
esac''')
r = R.internet(0)
esito("Wi-Fi spento: lo accende", r[0] and "l'ho acceso" in r[1][0])
esito("se va gia', non tocca niente", R.internet(0)[1] == ["Internet funziona."])

finto("wpctl", '''case "$1" in
 get-volume) [ -f $S/ok ] && echo "Volume: 0.60" || echo "Volume: 0.10 [MUTED]" ;;
 *) touch $S/ok ;;
esac''')
r = R.audio()
esito("audio muto e basso: corretto", r[0] and any("riattivato" in x for x in r[1]) and any("a metà" in x for x in r[1]))
os.remove(T + "/bin/wpctl")
finto("pactl", '''case "$1" in
 get-sink-volume) echo "Volume: front-left: 45875 / 70% / -9.29 dB" ;;
 get-sink-mute) echo "Mute: no" ;;
esac''')
r = R.audio()
esito("con pactl: tutto a posto", r[0] and r[1][0] == "Il volume è acceso e non è basso.")

finto("lpstat", '''case "$1" in
 -e) [ -f $S/stampante ] && echo Casa_Laser ;;
 -o) [ -f $S/coda ] && echo "Casa_Laser-1 luca 1024" ;;
 -p) [ -f $S/pausa ] && echo "printer Casa_Laser disabled since" || echo "printer Casa_Laser is idle." ;;
esac
true''')
finto("cancel", "rm -f $S/coda"); finto("cupsenable", "rm -f $S/pausa")
esito("nessuna stampante: propone di aggiungerla", R.stampante()[2][0] == "Aggiungi la stampante")
for f in ("stampante", "coda", "pausa"): open(T + "/" + f, "w").close()
r = R.stampante()
esito("pausa risolta, coda non toccata da sola", r[0] and os.path.exists(T + "/coda") and not os.path.exists(T + "/pausa") and r[2][1] == "coda")
esito("toglie la coda solo se chiesto", R.togli_coda()[0] and not os.path.exists(T + "/coda"))
finto("cupsenable", "exit 1"); open(T + "/pausa", "w").close()
esito("pausa che non si puo' togliere: lo dice", not R.stampante()[0])

os.makedirs(T + "/dati/Trash/files"); os.makedirs(T + "/cache/thumbnails")
for f in ("/dati/Trash/files/a", "/cache/thumbnails/b"):
    with open(T + f, "wb") as x: x.write(b"0" * 2_000_000)
r = R.spazio()
esito("toglie le miniature, non il cestino", not os.path.exists(T + "/cache/thumbnails/b") and os.path.exists(T + "/dati/Trash/files/a"))
esito("propone di svuotare il cestino", r[2] == ("Svuota il cestino", "cestino"))
R.svuota_cestino()
esito("svuota il cestino", not os.listdir(T + "/dati/Trash/files"))

if os.environ.get("FOTO"):
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont
    app = QApplication([]); app.setFont(QFont("Noto Sans", 10))
    g = {"__name__": "f"}; exec(compile(open(B + "/bin/sofios-assistenza").read(), "a", "exec"), g)
    os.remove(T + "/wifi")
    w = g["Finestra"](); w.show()
    w.mostra_esito(R.internet(0))
    for _ in range(5): app.processEvents()
    w.grab().save(os.environ["FOTO"] + "/assistenza.png")
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
