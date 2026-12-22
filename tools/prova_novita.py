#!/usr/bin/python3
"""Prove di «Novità di SofiOS» e controllo dei testi veri. Dalla radice: python3 tools/prova_novita.py
Con FOTO=cartella salva anche la schermata dell'archivio (serve PyQt6; usa dati d'esempio)."""
import glob, json, os, shutil, sys, tempfile
T = tempfile.mkdtemp(prefix="prova-novita-")
B = os.path.abspath("live/config/includes.chroot_after_packages/usr")
os.makedirs(T + "/dati"); os.makedirs(T + "/bin")
os.environ.update(SOFIOS_LIB=B + "/local/lib/sofios", SOFIOS_NOVITA=T + "/dati", XDG_CONFIG_HOME=T + "/conf", SOFIOS_VERSIONE=T + "/versione",
                  SOFIOS_POSE=B + "/share/plasma/plasmoids/org.sofios.mascotte/contents/images", SOFIOS_LIVE="0", PATH=T + "/bin", QT_QPA_PLATFORM="offscreen")
esiti = []
def esito(n, ok): esiti.append(ok); print("OK    " if ok else "ERRORE", n, flush=True)

# i testi veri: sempre chiari
vaghi = ("correzioni varie", "miglioramenti vari", "bug", "fix", "ottimizzazioni", "varie correzioni")
male = []
for f in glob.glob(B + "/share/sofios/novita/*.json"):
    d = json.load(open(f, encoding="utf-8"))
    if not d.get("data") or not d.get("voci"): male.append(os.path.basename(f) + ": manca data o voci")
    for v in d.get("voci", []):
        t = (v.get("titolo", "") + " " + v.get("testo", "")).lower()
        if not v.get("titolo") or len(v.get("testo", "")) < 20 or any(x in t.split() or (" " in x and x in t) for x in vaghi):
            male.append("%s: «%s»" % (os.path.basename(f), v.get("titolo")))
esito("testi veri chiari e con la data %s" % (male or ""), not male)

import importlib.util
from importlib.machinery import SourceFileLoader
try: import PyQt6
except ImportError: print("serve PyQt6"); sys.exit(1)
spec = importlib.util.spec_from_loader("n", SourceFileLoader("n", B + "/local/bin/sofios-novita")); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)

def novita(n, **altro):
    json.dump(dict({"versione": n, "data": "2027-01-%02d" % n, "voci": [{"titolo": "Esempio %d" % n, "testo": "Testo d'esempio della versione %d." % n}]}, **altro),
              open(T + "/dati/%d.json" % n, "w"))
def vista(): return int(open(N.VISTA).read())
def versione(n): open(T + "/versione", "w").write(str(n))

novita(1); novita(2); novita(10)
esito("archivio: tutte, dalla più nuova", [c["versione"] for c in N.da_mostrare(10, 10, True)] == [10, 2, 1])
esito("data scritta per esteso", N.intestazione({"data": "2027-01-02"}) == "2 gennaio 2027" and N.intestazione({"data": "boh", "versione": 3}) == "Versione 3")
with open(T + "/bin/notify-send", "w") as f: f.write('#!/bin/sh\nPATH=/usr/bin:/bin\necho "$@" > %s/avviso\n' % T)
os.chmod(T + "/bin/notify-send", 0o755)
novita(11, piccolo=True); versione(11); N.scrivi_vista(10); sys.argv = ["n"]
esito("piccola correzione: solo l'avviso", N.main() == 0 and "Esempio 11" in open(T + "/avviso").read() and vista() == 11)
esito("insieme a una grande serve la finestra", not all(c.get("piccolo") is True for c in N.da_mostrare(11, 2)))

if os.environ.get("FOTO"):
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont
    app = QApplication([]); app.setFont(QFont("Noto Sans", 10))
    for f in glob.glob(T + "/dati/*.json"): os.remove(f)
    shutil.copy(B + "/share/sofios/novita/1.json", T + "/dati/1.json")
    novita(2, data="2027-01-15", voci=[{"titolo": "Esempio: una cosa spostata", "testo": "Il tasto per la copia dei file ha cambiato posto.", "dove": "Impostazioni → Backup"}])
    N.LOGO = B + "/share/sofios/logo.png"
    w = N.Novita(N.tutte(), 2, archivio=True); w.show()
    for _ in range(5): app.processEvents()
    w.grab().save(os.environ["FOTO"] + "/novita.png")
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
