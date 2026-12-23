#!/usr/bin/env python3
"""Prova dell'avviso inchiostro con lpstat, lpoptions e notify-send finti (nessuna stampante vera)."""
import os, subprocess, sys, tempfile

PROG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios/inchiostro-avviso")
d = tempfile.mkdtemp()
def finto(nome, corpo):
    p = os.path.join(d, nome); open(p, "w").write("#!/bin/sh\n" + corpo + "\n"); os.chmod(p, 0o755)
finto("lpstat", 'echo "device for Casa: ipp://esempio"')
finto("lpoptions", f'cat {d}/opzioni')
finto("notify-send", f'printf "%s|" "$@" >> {d}/avvisi; echo >> {d}/avvisi')

def giro(opzioni):
    open(f"{d}/opzioni", "w").write(opzioni + "\n")
    open(f"{d}/avvisi", "w").close()
    subprocess.run([sys.executable, PROG], check=True, env=dict(os.environ, PATH=d + ":" + os.environ["PATH"], XDG_STATE_HOME=d))
    return open(f"{d}/avvisi").read()

base = "printer-info='Stampante di casa' marker-names='Black Cartridge,Color Cartridge' marker-types=ink-cartridge,ink-cartridge "
errori = 0
def controlla(cosa, ok):
    global errori; errori += not ok; print("ok " if ok else "NO ", cosa)

controlla("livelli buoni: nessun avviso", giro(base + "marker-levels=80,60") == "")
a = giro(base + "marker-levels=8,60"); controlla("nero all'8%", "Inchiostro quasi finito" in a and "nero al 8%" in a and "Stampante di casa" in a)
controlla("non ripete", giro(base + "marker-levels=7,60") == "")
a = giro(base + "marker-levels=7,5"); controlla("secondo colore: avvisa di nuovo", "colori al 5%" in a)
giro(base + "marker-levels=90,90")
controlla("dopo la ricarica riparte", "nero" in giro(base + "marker-levels=9,90"))
giro(base + "marker-levels=90,90")
controlla("livello sconosciuto: nessun avviso", giro(base + "marker-levels=-1,-3") == "")
controlla("vaschetta di scarto piena-bassa ignorata", giro("marker-levels=0 marker-types=waste-toner") == "")
a = giro("printer-state-reasons=toner-low-warning"); controlla("solo 'sta finendo'", "Toner quasi finito" in a)
print("errori:", errori); sys.exit(1 if errori else 0)
