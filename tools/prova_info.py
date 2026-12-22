#!/usr/bin/python3
"""Prove di «Informazioni su SofiOS»: versione, spazio e batteria su dati finti. Dalla radice: python3 tools/prova_info.py"""
import os, sys, tempfile, time, shutil

T = tempfile.mkdtemp(prefix="prova-info-")
B = os.path.abspath("live/config/includes.chroot_after_packages")
casa = T + "/casa"; bat = T + "/batterie"
for d in (casa + "/Immagini", casa + "/Documenti", bat + "/BAT0", bat + "/mouse"): os.makedirs(d, exist_ok=True)
open(casa + "/Immagini/foto.jpg", "wb").write(os.urandom(3_000_000)); open(casa + "/Documenti/a.pdf", "wb").write(os.urandom(1_000_000))
os.symlink(casa + "/Immagini", casa + "/Documenti/collegamento")
def scrivi(p, t): open(p, "w").write(t)
for k, v in {"type": "Battery", "capacity": "83", "energy_full": "45500000", "energy_full_design": "50000000"}.items(): scrivi(bat + "/BAT0/" + k, v)
for k, v in {"type": "Battery", "scope": "Device", "capacity": "10"}.items(): scrivi(bat + "/mouse/" + k, v)
scrivi(T + "/numero", "3\n"); scrivi(T + "/ultimo", str(time.mktime((2026, 12, 22, 12, 0, 0, 0, 0, -1))))
os.environ.update(HOME=casa, SOFIOS_VERSIONE=T + "/numero", SOFIOS_ULTIMO=T + "/ultimo", SOFIOS_BATTERIE=bat, SOFIOS_LIB=B + "/usr/local/lib/sofios",
                  SOFIOS_LOGO=B + "/usr/share/sofios/logo.png", QT_QPA_PLATFORM="offscreen")
sys.path.insert(0, B + "/usr/local/lib/sofios")
import info_computer as C

esiti = []
def esito(nome, ok): esiti.append(bool(ok)); print("OK    " if ok else "ERRORE", nome, flush=True)
esito("versione e data vere", C.versione() == ("1.0 · aggiornamento 3", "22/12/2026"))
esito("batteria: carica e salute, non il mouse", C.batteria() == "83% · salute 91%")
s = dict(C.spazio())
esito("foto e documenti contati, senza seguire i collegamenti", 3_000_000 <= s["Foto"] < 3_100_000 and 1_000_000 <= s["Documenti"] < 1_100_000)
os.remove(T + "/ultimo"); scrivi(T + "/numero", "0\n")
esito("mai aggiornato: niente data inventata", C.versione() == ("1.0", ""))
C.BATTERIE = T + "/niente"
esito("senza batteria non si mostra", C.batteria() == "")
scrivi(T + "/numero", "3\n"); scrivi(T + "/ultimo", str(time.time())); C.BATTERIE = bat
if os.environ.get("FOTO"):
    from PyQt6.QtWidgets import QApplication
    app = QApplication([])
    g = {"__name__": "f"}; exec(compile(open(B + "/usr/local/bin/sofios-info").read().replace('\nif __name__ == "__main__": sys.exit(main())', ""), "i", "exec"), g)
    w = g["Info"](); w.show()
    while w.spazio is None: app.processEvents(); time.sleep(0.05)
    w.mostra_spazio()
    for _ in range(5): app.processEvents()
    w.grab().save(os.environ["FOTO"])
shutil.rmtree(T)
print("RIEPILOGO: %d su %d" % (sum(esiti), len(esiti)))
sys.exit(0 if all(esiti) else 1)
