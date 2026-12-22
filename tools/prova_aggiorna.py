#!/usr/bin/python3
"""Prove di «Aggiorna SofiOS» con un aggiornamento firmato finto e un apt finto. Dalla radice: python3 tools/prova_aggiorna.py"""
import json, os, shutil, subprocess, sys, tempfile, time

T = tempfile.mkdtemp(prefix="prova-aggiorna-")
B = os.path.abspath("live/config/includes.chroot_after_packages/usr/local")
S = T + "/server"; R = T + "/radice"; X = T + "/pacchetto"
for d in (S, R, X + "/files/usr/share/sofios/novita", T + "/casa", T + "/bin"): os.makedirs(d, exist_ok=True)
subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", T + "/k"], check=True)
open(T + "/signers", "w").write("sofios-aggiornamenti " + open(T + "/k.pub").read())
open(T + "/versione", "w").write("1\n")

def pacchetto(script="exit 0"):
    open(X + "/VERSIONE", "w").write("2\n"); open(X + "/aggiorna.sh", "w").write(script + "\n")
    json.dump({"voci": [{"titolo": "Backup più chiaro", "testo": "Ti avvisa se non riesce e cerca i file nelle copie."}]},
              open(X + "/files/usr/share/sofios/novita/2.json", "w"))
    subprocess.run(["tar", "-czf", S + "/aggiornamento.tar.gz", "-C", X, "VERSIONE", "aggiorna.sh", "files"], check=True)
    if os.path.exists(S + "/aggiornamento.tar.gz.sig"): os.remove(S + "/aggiornamento.tar.gz.sig")
    subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", T + "/k", "-n", "sofios-update", S + "/aggiornamento.tar.gz"], check=True)
    open(S + "/versione.txt", "w").write("2\n")

# apt finto: il comportamento si sceglie col file «modo»
open(T + "/bin/apt-get", "w").write('''#!/bin/sh
modo=$(cat %s/modo 2>/dev/null)
case " $* " in
  *" update "*) [ "$modo" = senzarete ] && { echo "E: Failed to fetch http://x  Temporary failure resolving 'x'"; exit 100; }; exit 0 ;;
  *" -s "*) [ -f %s/installato ] || printf 'Inst linux-image-amd64 [1] (2)\\nInst firefox-esr [1] (2)\\n'; exit 0 ;;
  *--download-only*) [ "$modo" = blocco ] && sleep 60; exit 0 ;;
  *) [ "$modo" = pieno ] && { echo "E: You don't have enough free space in /var/cache/apt/archives/."; exit 100; }; touch %s/installato; exit 0 ;;
esac
''' % (T, T, T))
open(T + "/bin/dpkg", "w").write("#!/bin/sh\nexit 0\n")
open(T + "/bin/notify-send", "w").write('#!/bin/sh\necho "$@" >> %s/notifiche\n' % T)
for f in os.listdir(T + "/bin"): os.chmod(T + "/bin/" + f, 0o755)
os.environ.update(SOFIOS_URL="file://" + S, SOFIOS_SIGNERS=T + "/signers", SOFIOS_ROOT=R, SOFIOS_VERSIONE=T + "/versione",
                  SOFIOS_LOCK=T + "/lock", SOFIOS_PROVA="1", SOFIOS_PROVA_SCRIPT="1", SOFIOS_AGGIORNA=B + "/bin/sofios-aggiorna",
                  SOFIOS_AGGIORNAMENTI=T + "/aggiornamenti.json", SOFIOS_ULTIMO=T + "/ultimo", SOFIOS_AGGIORNA_AIUTANTE=B + "/lib/sofios/aggiorna-aiutante",
                  SOFIOS_AGGIORNA_FERMO="3", SOFIOS_LIB=B + "/lib/sofios", HOME=T + "/casa", XDG_STATE_HOME=T + "/stato",
                  QT_QPA_PLATFORM="offscreen", PATH=T + "/bin:" + os.environ["PATH"])
sys.path.insert(0, B + "/lib/sofios")
import aggiorna_motore as M

esiti = []
def esito(nome, ok): ok = bool(ok); esiti.append(ok); print("OK    " if ok else "ERRORE", nome, flush=True)
def modo(m): open(T + "/modo", "w").write(m)
def versione(): return open(T + "/versione").read().strip()

pacchetto(); d = M.controlla()
esito("controllo: versione, novità in chiaro e pacchetti", d["sofios"] == 2 and d["novita"][0]["titolo"] == "Backup più chiaro" and d["pacchetti"] == 2)
esito("il controllo non installa niente", versione() == "1" and not os.path.exists(T + "/installato"))
for _ in range(2): subprocess.run([B + "/lib/sofios/aggiorna-avviso"], check=True)
esito("un avviso solo", len(open(T + "/notifiche").readlines()) == 1)

pacchetto("exit 1"); r = M.installa()
esito("passaggio fallito: non dice «aggiornato»", versione() == "1" and any("non è riuscito" in e for e in r["errori"]) and "SofiOS" not in r["fatto"])
esito("il resto va avanti lo stesso e chiede il riavvio", "sistema e programmi" in r["fatto"] and r["riavvio"])
os.remove(T + "/installato"); pacchetto(); modo("pieno"); r = M.installa()
esito("disco pieno: lo dice", r["errori"] == ["Sistema e programmi: Sul disco non c'è abbastanza spazio."] and versione() == "2")
modo("senzarete"); r = M.installa()
esito("senza Internet: lo dice", r["errori"] == ["Sistema e programmi: Manca il collegamento a Internet."])
modo("blocco"); inizio = time.time(); r = M.installa()
esito("se si blocca si ferma e avvisa", "bloccato" in r["errori"][0] and time.time() - inizio < 30)
modo(""); passi = []; r = M.installa(passi.append)
esito("al secondo tentativo riesce", not r["errori"] and json.load(open(M.ELENCO))["pacchetti"] == 0)

# la finestra
from PyQt6.QtWidgets import QApplication
app = QApplication([])
sorgente = open(B + "/bin/sofios-aggiorna-finestra").read().replace('\nif __name__ == "__main__": sys.exit(main())', "")
g = {"__name__": "finestra"}; exec(compile(sorgente, "finestra", "exec"), g)
def aspetta(c, secondi=30):
    fine = time.time() + secondi
    while time.time() < fine and not c(): app.processEvents(); time.sleep(0.05)
    return c()
def foto(w, nome):
    if os.environ.get("FOTO"): w.adjustSize(); app.processEvents(); w.grab().save("%s/%s.png" % (os.environ["FOTO"], nome))
os.remove(T + "/installato"); open(T + "/versione", "w").write("1\n"); os.remove(M.ELENCO)
w = g["Aggiorna"](); w.show(); w.vai.click()
esito("finestra: mostra le novità e «Aggiorna adesso»", aspetta(lambda: w.vai.text() == "Aggiorna adesso"))
foto(w, "a-novita")
w.avvia("installa"); w.passo({"testo": "Installo: non spegnere il computer…"}); w.passo({"percento": 64}); foto(w, "b-installa")
esito("finestra: a fine lavoro «Riavvia ora» o «Più tardi»", aspetta(lambda: w.vai.text() == "Riavvia ora") and w.chiudi.text() == "Più tardi")
foto(w, "c-riavvio")
os.remove(T + "/installato"); modo("senzarete"); w = g["Aggiorna"](); w.show(); w.avvia("installa")
esito("finestra: errore col motivo e «Riprova»", aspetta(lambda: w.vai.text() == "Riprova") and "Internet" in w.stato.text())
foto(w, "d-errore")
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
