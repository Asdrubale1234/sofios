"""Dati per «Informazioni su SofiOS»: versione vera, cosa occupa il disco, batteria."""
import datetime, glob, os, shutil, stat, subprocess
from sofios_info import VERSIONE

NUMERO = os.environ.get("SOFIOS_VERSIONE", "/etc/sofios/versione")
ULTIMO = os.environ.get("SOFIOS_ULTIMO", "/var/lib/sofios/ultimo-aggiornamento")
BATTERIE = os.environ.get("SOFIOS_BATTERIE", "/sys/class/power_supply")
PROGRAMMI = ["/usr", "/opt", "/var/lib/flatpak", "/var/lib/waydroid"]

def leggi(percorso):
    try:
        with open(percorso) as f: return f.read().strip()
    except (OSError, UnicodeDecodeError): return ""

def versione():
    """(«1.0 · aggiornamento 3», «22/12/2026» oppure «»)"""
    n = "".join(c for c in leggi(NUMERO) if c.isdigit())
    testo = VERSIONE + (" · aggiornamento %d" % int(n) if n and int(n) else "")
    try: quando = datetime.datetime.fromtimestamp(float(leggi(ULTIMO))).strftime("%d/%m/%Y")
    except (ValueError, OSError, OverflowError): quando = ""
    return testo, quando

def peso(cartelle):
    """byte occupati, senza seguire collegamenti ne' uscire su altri dischi"""
    totale, visti = 0, set()
    for base in cartelle:
        try: disco = os.lstat(base).st_dev
        except OSError: continue
        da_fare = [base]
        while da_fare:
            try:
                with os.scandir(da_fare.pop()) as voci:
                    for v in voci:
                        try: s = v.stat(follow_symlinks=False)
                        except OSError: continue
                        if (s.st_dev, s.st_ino) in visti: continue
                        visti.add((s.st_dev, s.st_ino))
                        if stat.S_ISDIR(s.st_mode):
                            if s.st_dev == disco: da_fare.append(v.path)
                        else: totale += s.st_blocks * 512
            except OSError:
                continue
    return totale

def cartella_xdg(nome, predefinita):
    casa = os.path.expanduser("~")
    try:
        p = subprocess.run(["xdg-user-dir", nome], capture_output=True, text=True, timeout=5).stdout.strip()
        if p and p != casa: return p
    except (OSError, subprocess.TimeoutExpired): pass
    return os.path.join(casa, predefinita)

def spazio(radice="/"):
    """[(nome, byte)] con «Altro» e «Libero»: la somma e' il disco"""
    u = shutil.disk_usage(radice)
    casa = os.path.expanduser("~")
    foto = peso([cartella_xdg("PICTURES", "Immagini"), os.path.join(casa, "SofiOS", "Foto")])
    documenti = peso([cartella_xdg("DOCUMENTS", "Documenti")])
    programmi = peso(PROGRAMMI)
    altro = max(0, u.total - u.free - foto - documenti - programmi)
    return [("Foto", foto), ("Documenti", documenti), ("Programmi", programmi), ("Altro", altro), ("Libero", u.free)]

def batteria():
    """«83% · salute 91%», oppure «» sui computer senza batteria"""
    righe = []
    for b in sorted(glob.glob(os.path.join(BATTERIE, "*"))):
        if leggi(os.path.join(b, "type")) != "Battery" or leggi(os.path.join(b, "scope")) == "Device": continue    # non mouse e tastiere
        carica = leggi(os.path.join(b, "capacity"))
        if not carica.isdigit(): continue
        testo = "%d%%" % min(100, int(carica))
        for tipo in ("energy", "charge"):
            piena, nuova = leggi(os.path.join(b, tipo + "_full")), leggi(os.path.join(b, tipo + "_full_design"))
            if piena.isdigit() and nuova.isdigit() and int(nuova) > 0:
                testo += " · salute %d%%" % min(100, round(100 * int(piena) / int(nuova))); break
        righe.append(testo)
    return ", ".join(righe)
