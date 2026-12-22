#!/usr/bin/python3
"""Prove del backup con restic vero, su cartelle finte: copia, recupero, password, frequenza, fstab e finestra.
Si lancia dalla radice del repository: python3 tools/prova_backup.py (servono restic e PyQt6)."""
import json, os, shutil, sys, tempfile, time

T = tempfile.mkdtemp(prefix="prova-backup-")
B = os.path.abspath("live/config/includes.chroot_after_packages/usr/local")
os.environ.update(SOFIOS_BACKUP_ETC=T + "/etc", SOFIOS_BACKUP_PROVA_DISCO=T + "/disco", RESTIC_CACHE_DIR=T + "/cache",
                  SOFIOS_BACKUP_AIUTANTE=B + "/lib/sofios/backup-aiutante", SOFIOS_LIB=B + "/lib/sofios",
                  HOME=T + "/casa", QT_QPA_PLATFORM="offscreen")
sys.path.insert(0, B + "/lib/sofios")
import backup_motore as M
import ripristino_sistema as R

esiti = []
def esito(nome, ok): esiti.append(ok); print("OK    " if ok else "ERRORE", nome, flush=True)
def rifiutato(f):
    try: f(); return False
    except M.Errore: return True

casa = T + "/casa"; doc = casa + "/Documenti"; mia = casa + "/Cartella mia"
for d in (doc, mia + "/sotto", T + "/disco"): os.makedirs(d, exist_ok=True)
open(doc + "/lettera.txt", "w").write("uno"); open(mia + "/sotto/a.txt", "w").write("due")

esito("password corta rifiutata", rifiutato(lambda: M.prepara("x", "Disco", "corta")))
M.prepara("x", "Disco di prova", "password-di-prova")
esito("la password non e' leggibile da altri", os.stat(M.CHIAVE).st_mode & 0o777 == 0o600)
esito("password sbagliata su un disco gia' usato", rifiutato(lambda: M.prepara("x", "Disco", "altra-password")))
M.imposta([doc, mia], False, "giorno")
esito("al primo giro e' da fare", M.da_fare())
M.esegui()
esito("subito dopo non e' da fare", not M.da_fare())
esito("dopo un giorno si'", M.da_fare(time.time() + 25 * 3600))
M.imposta([doc, mia], False, "settimana")
esito("settimanale: dopo un giorno no, dopo 8 si'", not M.da_fare(time.time() + 25 * 3600) and M.da_fare(time.time() + 8 * 86400))
M.imposta([doc, mia], False, "mai")
esito("mai: non parte da solo", not M.da_fare(time.time() + 99 * 86400))

# avvisi del backup automatico
M.imposta([doc, mia], False, "giorno"); G = 86400
esito("appena fatto il backup, nessun avviso", M.avviso() == "")
M.esegui(); vero = M.esegui
def guasto(): raise M.Errore("Il disco del backup è pieno.")
M.esegui = guasto
esito("il backup automatico fallisce", rifiutato(lambda: (M.segna_stato(ultimo=0), M.automatico())))
esito("avviso col motivo", M.avviso() == "Backup non riuscito: il disco del backup è pieno.")
M.segna_stato(ultimo=time.time())
esito("dopo 7 giorni, disco staccato", M.avviso(time.time() + 7 * G + 60, []) == "Non fai un backup da 7 giorni. Collega il disco.")
M.esegui = vero; M.esegui()
esito("un backup riuscito toglie l'avviso", M.avviso() == "")
M.imposta([doc, mia], False, "settimana")
esito("settimanale: a 7 giorni ancora zitto, a 8 avvisa", M.avviso(time.time() + 7 * G + 60) == "" and "8 giorni" in M.avviso(time.time() + 8 * G + 60))
M.imposta([doc, mia], False, "mai")
esito("con «Mai» nessun avviso", M.avviso(time.time() + 30 * G) == "")
M.segna_stato(ultimo=time.time() - 30 * G); M.imposta([doc, mia], False, "giorno")
esito("da «Mai» a ogni giorno il conto riparte", M.avviso() == "")
M.imposta([doc, mia], False, "mai")

repo = M.archivio(T + "/disco"); k = "password-di-prova"
copia = M.copie(repo, k)[0]["id"]
esito("si vede cosa c'e' nella cartella", [v["nome"] for v in M.contenuto(repo, k, copia, mia)] == ["sotto"])
os.remove(doc + "/lettera.txt")
f = M.recupera(repo, k, copia, doc + "/lettera.txt", T + "/recuperati")
esito("recupera un file cancellato", open(f).read() == "uno" and not os.path.exists(doc + "/lettera.txt"))
time.sleep(1.1)
c = M.recupera(repo, k, copia, mia, T + "/recuperati")
esito("recupera una cartella", open(c + "/sotto/a.txt").read() == "due")

f = R.nuovo_fstab("UUID=v / ext4 defaults 0 1\nUUID=s none swap sw 0 0\nUUID=d /dati ext4 defaults 0 2\nUUID=z /corta ext4\n", "R", "E")
esito("fstab rifatto, disco in piu' tenuto, swap tolto", "UUID=R / btrfs subvol=/@" in f and "UUID=v" not in f and "swap" not in f
      and "UUID=d /dati ext4 defaults,nofail" in f and "UUID=z /corta ext4 defaults,nofail" in f)

# la finestra: sceglie, salva, fa il backup e apre il recupero passando dall'aiutante vero
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QApplication
from importlib.machinery import SourceFileLoader
app = QApplication([])
sorgente = open(B + "/bin/sofios-backup").read().replace("\nmain()\n", "\n")
g = {"__name__": "finestra"}; exec(compile(sorgente, "sofios-backup", "exec"), g)
M.imposta([doc], False, "giorno")
w = g["Finestra"](); w.show()
def aspetta(condizione, secondi=30):
    fine = time.time() + secondi
    while time.time() < fine and not condizione(): app.processEvents(); time.sleep(0.05)
    return condizione()
open(doc + "/nuovo.txt", "w").write("tre")
prima = len(M.copie(repo, k)); w.backup()
esito("tasto «Fai il backup adesso»", aspetta(lambda: w.messaggio.text() == "Backup fatto.") and len(M.copie(repo, k)) == prima + 1)
r = g["Recupera"](w); r.show()
esito("finestra Recupera: elenca le copie e i file", aspetta(lambda: r.elenco.count() > 0))
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
