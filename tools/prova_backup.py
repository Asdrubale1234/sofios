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

# --- ritrovare le copie dopo una reinstallazione ---
os.environ["SOFIOS_BACKUP_NOME"] = "pc-nuovo"
with M.disco_aperto("x") as radice: nomi = M.archivi(radice)
esito("sul disco si vedono i computer", len(nomi) == 1)
vecchio = nomi[0]
os.remove(M.CONFIG)
M.prepara("x", "Disco", "password-di-prova", vecchio)
esito("computer con nome nuovo: continua le copie di prima", M.config()["archivio"] == vecchio and bool(M.copie(M.archivio(T + "/disco"), k)))
M.prepara("x", "Disco", "altra-password-1", nuovo=True)
esito("«No»: nasce un backup nuovo, il vecchio resta", M.config()["archivio"] == "pc-nuovo" and os.path.exists(T + "/disco/SofiOS-Backup/%s/config" % vecchio))
M.prepara("x", "Disco", "altra-password-2", nuovo=True)
esito("stesso nome ma altro computer: nome diverso", M.config()["archivio"] == "pc-nuovo-2")
esito("un nome con percorso non esce dalla cartella", rifiutato(lambda: M.archivio(T + "/disco", "..")))
M.prepara("x", "Disco", "password-di-prova", vecchio)

# --- cerca un file, con le versioni ---
M.imposta([doc, mia], False, "mai")
open(doc + "/bolletta[1].txt", "w").write("prima"); M.esegui()
time.sleep(1.1); open(doc + "/bolletta[1].txt", "w").write("seconda, più lunga"); M.esegui()
voci = M.cerca(repo, k, "BOLLETTA[")
esito("cerca: due versioni dello stesso file", [v["cartella"] for v in voci] == [False, False])
vecchia = M.recupera(repo, k, voci[-1]["copia"], voci[-1]["percorso"], T + "/recuperati")
esito("si recupera la versione di prima", open(vecchia).read() == "prima")
esito("una lettera sola non basta", rifiutato(lambda: M.cerca(repo, k, "a")))

# --- percentuale e Ferma ---
open(mia + "/grosso.bin", "wb").write(os.urandom(120 * 1024 * 1024))
import threading
passi = []; ferma = threading.Event(); n = M.copie(repo, k)[0]["id"]
def passo(d):
    passi.append(d)
    if "percento" in d: ferma.set()
os.environ["RESTIC_PROGRESS_FPS"] = "50"
esito("«Ferma» interrompe il backup", rifiutato(lambda: M.esegui(passo, ferma)) and M.copie(repo, k)[0]["id"] == n)
passi.clear(); M.esegui(passi.append)
esito("arriva la percentuale", any(d.get("percento", -1) >= 0 and "resta" in d for d in passi))
del os.environ["RESTIC_PROGRESS_FPS"]
with M.uno_alla_volta(): esito("due backup insieme no", rifiutato(M.esegui))

# --- controllo mensile ---
M.imposta([doc], False, "mai"); M.togli_stato("controllo_da"); M.automatico()
esito("il controllo parte dopo un mese, non subito", not M.controllo_da_fare() and M.controllo_da_fare(time.time() + 31 * 86400))
esito("controllo su copie sane", M.controlla_copie()["bene"] and "tutto bene" in M.stato_controllo())
M.segna_stato(controllo=dict(M.leggi_json(M.STATO, {})["controllo"], quando=0))
esito("il mese dopo rilegge un'altra parte", M.controlla_copie()["parte"] == 2)
import glob, shutil as sh
sh.copytree(repo, T + "/sano")
for p in glob.glob(repo + "/data/*/*"):
    os.chmod(p, 0o600); b = bytearray(open(p, "rb").read()); b[len(b) // 2] ^= 255; open(p, "wb").write(bytes(b))
esiti_parti = [M.controlla_copie()["bene"] for _ in range(M.PARTI_CONTROLLO)]
esito("il controllo trova i dati rovinati", False in esiti_parti)
M.segna_stato(controllo={"quando": time.time(), "parte": 1, "bene": False})
esito("e avvisa dicendo cosa fare", "altro disco" in M.avviso())
sh.rmtree(repo); sh.move(T + "/sano", repo); M.togli_stato("controllo")

# --- disco pieno, su un disco vero piccolo ---
import subprocess
piccolo = T + "/piccolo"; os.makedirs(piccolo)
if subprocess.run(["mount", "-t", "tmpfs", "-o", "size=150M", "tmpfs", piccolo], capture_output=True).returncode != 0:
    print("SALTATO disco pieno: qui non posso montare un disco di prova")
else:
    try:
        os.environ["SOFIOS_BACKUP_PROVA_DISCO"] = piccolo; M.RISERVA = 10 * 1024 * 1024
        M.prepara("y", "Piccolo", "password-di-prova"); grossa = casa + "/grossa"; os.makedirs(grossa)
        M.imposta([grossa], False, "mai"); r2 = M.archivio(piccolo); tolte_note = ""
        for i in range(7):
            open(grossa + "/dati.bin", "wb").write(os.urandom(30 * 1024 * 1024)); time.sleep(1.1)
            e = M.esegui(); tolte_note = e["nota"] or tolte_note
        esito("disco pieno: toglie le vecchie e il backup riesce", "Disco pieno: ho tolto" in tolte_note and len(M.copie(r2, k)) >= 3)
        print("      ", tolte_note)
        ultime = [c["id"] for c in M.copie(r2, k)[:3]]
        open(grossa + "/enorme.bin", "wb").write(os.urandom(140 * 1024 * 1024))
        try: M.esegui(); detto = ""
        except M.Errore as e: detto = str(e)
        esito("se non basta lo dice e le ultime 3 restano", "disco più grande" in detto and [c["id"] for c in M.copie(r2, k)[:3]] == ultime)
        print("      ", detto)
        os.remove(grossa + "/enorme.bin"); open(grossa + "/dati.bin", "wb").write(os.urandom(5 * 1024 * 1024))
        M.esegui(); esito("dopo, il backup normale funziona ancora", M.restic(r2, ["check"], k).returncode == 0)
    finally:
        os.environ["SOFIOS_BACKUP_PROVA_DISCO"] = T + "/disco"; subprocess.run(["umount", piccolo])
M.prepara("x", "Disco di prova", "password-di-prova", vecchio); M.togli_stato("nota")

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
prima = M.copie(repo, k)[0]["id"]; w.backup()
aspetta(lambda: not w.aiutante.occupato() and w.adesso.isEnabled() and w.messaggio.text().startswith("Backup"), 60); print("      ", w.messaggio.text())
esito("tasto «Fai il backup adesso»", aspetta(lambda: w.messaggio.text() == "Backup fatto.") and M.copie(repo, k)[0]["id"] != prima)
r = g["Recupera"](w); r.show()
esito("finestra Recupera: elenca le copie e i file", aspetta(lambda: r.elenco.count() > 0 and not r.aiutante.occupato()))
r.parola.setText("bolletta"); r.cerca()
esito("finestra Recupera: la ricerca passa dall'aiutante", aspetta(lambda: r.cercando and r.elenco.count() >= 1 and not r.aiutante.occupato()))
open(mia + "/altro.bin", "wb").write(os.urandom(200 * 1024 * 1024))
M.imposta([doc, mia], False, "mai"); w = g["Finestra"](); w.show(); n = M.copie(repo, k)[0]["id"]
os.environ["RESTIC_PROGRESS_FPS"] = "50"
w.backup(); aspetta(lambda: "%" in w.messaggio.text()); w.ferma()
esito("tasto «Ferma» della finestra", aspetta(lambda: w.messaggio.text() == "Backup fermato.") and M.copie(repo, k)[0]["id"] == n)
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
