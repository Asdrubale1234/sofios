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

frasi = {"non sento niente": "audio", "il pc è lentissimo!!": "lento", "nn va il wi-fi": "internet", "la stanpante non va": "stampante",
         "mi si è bloccato tutto": "bloccato", "le scritte sono troppo piccole": "schermo", "ho dimenticato la pasword": "password",
         "il computer non si accende": "avvio", "la chiavetta non si vede": "usb", "non si apre il file": "file", "scotta e fa rumore": "caldo"}
sbagliate = {f: R.capisci(f) for f, c in frasi.items() if R.capisci(f)[:1] != [c]}
esito("capisce le frasi scritte in modi diversi %s" % (sbagliate or ""), not sbagliate)
esito("frase senza senso: non tira a indovinare", R.capisci("banana azzurra") == [])
esito("ogni problema ha controllo o guida", all(c in R.CONTROLLI or R.PROBLEMI[c][2] for c in R.PROBLEMI))

try: import PyQt6
except ImportError: PyQt6 = None
if PyQt6:
    from PyQt6.QtWidgets import QApplication
    app = QApplication([])
    g = {"__name__": "f"}; exec(compile(open(B + "/bin/sofios-assistenza").read(), "a", "exec"), g)
    w = g["Finestra"](); w.testo.setPlainText("La stampante fa righe nere"); w.close()
    w = g["Finestra"](); w.show()
    esito("il testo resta dopo la chiusura", w.testo.toPlainText() == "La stampante fa righe nere" and w.ripreso.isVisible())
    esito("la bozza la legge solo chi l'ha scritta", os.stat(g["BOZZA"]).st_mode & 0o777 == 0o600)
    if os.environ.get("FOTO"):
        for _ in range(5): app.processEvents()
        alto = w.testo.geometry().top() - 30; basso = w.ripreso.geometry().bottom() + 12
        w.dentro.grab().copy(0, alto, w.dentro.width(), basso - alto).save(os.environ["FOTO"] + "/bozza.png")
    sporco = "luca su pc-casa: mario@posta.it 192.168.1.20 aa:bb:cc:dd:ee:ff fe80::1a2b SSID='Casa Rossi' /home/luca/segreto.pdf"
    pulito = g["pulisci"](sporco, "luca", "pc-casa")
    esito("errori ripuliti", not any(x in pulito for x in ("luca", "pc-casa", "mario", "192.168", "aa:bb", "fe80", "Rossi", "segreto")))
    esito("l'ora non si tocca", g["pulisci"]("12:30 kernel: errore", "luca", "pc") == "12:30 kernel: errore")
    finto("journalctl", """echo '{"MESSAGE":"Errore audio: nessuna uscita trovata","SYSLOG_IDENTIFIER":"pipewire","__REALTIME_TIMESTAMP":"1766400000000000"}'""")
    w.metti_errori()
    esito("errori allegati e visibili", "pipewire: Errore audio" in w.errori.toPlainText() and "Ultimi errori" in w.corpo())
    if os.environ.get("FOTO"):
        for _ in range(5): app.processEvents()
        alto = w.errori.geometry().top() - 14; basso = w.togli_errori.geometry().bottom() + 12
        w.dentro.grab().copy(0, alto, w.dentro.width(), basso - alto).save(os.environ["FOTO"] + "/errori.png")
    w.via_errori()
    esito("errori tolti: non partono", "Ultimi errori" not in w.corpo())
    # invio diretto, con un server finto su questo computer
    import json, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from PyQt6.QtGui import QImage, QColor
    ricevuti, risposte = [], []
    class Finto(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            ricevuti.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            stato, corpo = risposte.pop(0)
            self.send_response(stato); self.end_headers(); self.wfile.write(json.dumps(corpo).encode())
    s = ThreadingHTTPServer(("127.0.0.1", 0), Finto); threading.Thread(target=s.serve_forever, daemon=True).start()
    g["SERVER"] = "http://127.0.0.1:%d/invia" % s.server_port
    img = QImage(3000, 2000, QImage.Format.Format_RGB32); img.fill(QColor("red")); img.save(T + "/foto.png")
    w.aggiungi(T + "/foto.png"); w.mail.setText("prova@example.com")
    def invia(stato, corpo):
        risposte.append((stato, corpo)); w.manda()
        fine = time.time() + 10
        while not w.invia.isEnabled() and time.time() < fine: app.processEvents(); time.sleep(0.02)
    def scatta(nome):
        if not os.environ.get("FOTO"): return
        for _ in range(5): app.processEvents()
        alto = w.mail.geometry().top() - 34; basso = w.invia.geometry().bottom() + 14
        w.dentro.grab().copy(0, alto, w.dentro.width(), basso - alto).save(os.environ["FOTO"] + "/" + nome)
    invia(429, {"ok": False, "errore": "troppi"})
    esito("invio rifiutato: lo spiega e il testo resta", "Aspetta un minuto" in w.risultato.text() and w.testo.toPlainText() and os.path.exists(g["BOZZA"]))
    scatta("errore.png")
    invia(200, {"ok": True})
    f = QImage(); f.loadFromData(__import__("base64").b64decode(ricevuti[-1]["foto"][0]))
    esito("parte con testo, mail e foto rimpicciolita", ricevuti[-1]["mail"] == "prova@example.com" and "stampante" in ricevuti[-1]["testo"] and f.width() == 1600)
    esito("inviato: niente bozza e niente allegati", "Messaggio inviato" in w.risultato.text() and not os.path.exists(g["BOZZA"]) and not w.allegati)
    scatta("inviato.png")
    s.shutdown()
    w.testo.clear()
    esito("testo cancellato: niente bozza", not os.path.exists(g["BOZZA"]))

if os.environ.get("FOTO"):
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont
    app = QApplication.instance() or QApplication([]); app.setFont(QFont("Noto Sans", 10))
    g = {"__name__": "f"}; exec(compile(open(B + "/bin/sofios-assistenza").read(), "a", "exec"), g)
    w = g["Finestra"](); w.show()
    w.domanda.setText("il pc è lentissimo e scotta"); w.cerca()
    for _ in range(5): app.processEvents()
    w.grab().save(os.environ["FOTO"] + "/assistenza.png")
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
