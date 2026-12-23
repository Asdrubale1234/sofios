# Le cose che il Benvenuto di SofiOS sa fare davvero: Wi-Fi, grandezza delle scritte, chiaro/scuro, vecchi file, impronta.
import json, os, shutil, subprocess

def esegui(cmd, ingresso=None, secondi=30):
    try:
        return subprocess.run(cmd, input=ingresso, capture_output=True, text=True, timeout=secondi)
    except (OSError, subprocess.SubprocessError):
        return None

def cartella_config():
    return os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")

# ---------------------------------------------------------------- Wi-Fi
def _campi(riga):
    """nmcli -t separa con «:» e scrive «\\:» quando i due punti fanno parte del nome"""
    campi, c, i = [""], 0, 0
    while i < len(riga):
        if riga[i] == "\\" and i + 1 < len(riga): campi[-1] += riga[i + 1]; i += 2; continue
        if riga[i] == ":": campi.append("")
        else: campi[-1] += riga[i]
        i += 1
    return campi

def leggi_reti(testo):
    reti = {}
    for riga in testo.splitlines():
        c = _campi(riga)
        if len(c) != 4 or not c[3]: continue
        r = {"nome": c[3], "usata": c[0] == "*", "segnale": int(c[1] or 0), "protetta": c[2] not in ("", "--")}
        v = reti.get(r["nome"])
        if not v or (r["usata"], r["segnale"]) > (v["usata"], v["segnale"]): reti[r["nome"]] = r
    return sorted(reti.values(), key=lambda r: (not r["usata"], -r["segnale"]))

def reti():
    r = esegui(["nmcli", "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID", "device", "wifi", "list"])
    return leggi_reti(r.stdout) if r and r.returncode == 0 else []

def collegati(nome, password):
    """la password passa da standard input, cosi' non si vede nell'elenco dei processi"""
    if password:
        r = esegui(["nmcli", "--ask", "device", "wifi", "connect", nome], password + "\n", 60)
    else:
        r = esegui(["nmcli", "device", "wifi", "connect", nome], None, 60)
    return bool(r and r.returncode == 0)

def in_rete():
    r = esegui(["nmcli", "-t", "-f", "STATE", "general"])
    return bool(r and r.stdout.strip().startswith("connected"))

# ---------------------------------------------------------------- scritte
GRANDEZZE = (("Normale", 10), ("Grande", 12), ("Molto grande", 14))

def grandezza():
    r = esegui(["kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "font"])
    try: return int(float(r.stdout.split(",")[1]))
    except (AttributeError, IndexError, ValueError): return 10

def font(punti):
    return "Inter,%d,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" % punti

def imposta_grandezza(punti):
    for gruppo, chiave, p in (("General", "font", punti), ("General", "menuFont", punti), ("General", "toolBarFont", punti),
                              ("General", "smallestReadableFont", punti - 2), ("WM", "activeFont", punti)):
        esegui(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", gruppo, "--key", chiave, font(p)])
    # avvisa i programmi gia' aperti (1 = sono cambiati i caratteri)
    esegui(["dbus-send", "--session", "--type=signal", "/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange", "int32:1", "int32:0"])

# ---------------------------------------------------------------- chiaro / scuro / automatico
TEMI = {"chiaro": "org.sofios.light", "scuro": "org.sofios.desktop"}

def file_auto():
    return os.path.join(cartella_config(), "sofios-tema-auto")

def tema_auto():
    """(«HHMM» da cui e' chiaro, «HHMM» da cui e' scuro) oppure None"""
    try:
        with open(file_auto()) as f: c, s = f.read().split()
        return c, s
    except (OSError, ValueError):
        return None

def applica_tema(nome):
    esegui(["plasma-apply-lookandfeel", "-a", TEMI[nome]], secondi=60)

def scegli_tema(nome, chiaro_da="0700", scuro_da="1900"):
    if nome == "auto":
        os.makedirs(cartella_config(), exist_ok=True)
        with open(file_auto(), "w") as f: f.write("%s %s\n" % (chiaro_da, scuro_da))
        esegui(["/usr/local/lib/sofios/tema-orario", "--subito"], secondi=90)
    else:
        try: os.remove(file_auto())
        except OSError: pass
        applica_tema(nome)

# ---------------------------------------------------------------- portare le proprie cose
CARTELLE = {"documents": "Documenti", "documenti": "Documenti", "pictures": "Immagini", "immagini": "Immagini",
            "desktop": "Scrivania", "scrivania": "Scrivania", "music": "Musica", "musica": "Musica",
            "videos": "Video", "video": "Video", "movies": "Video"}

def da_copiare(origine):
    """le cartelle riconosciute dentro quella scelta; se non ce ne sono, tutta la cartella va in Documenti"""
    trovate = [(os.path.join(origine, n), CARTELLE[n.lower()]) for n in sorted(os.listdir(origine))
               if n.lower() in CARTELLE and os.path.isdir(os.path.join(origine, n))]
    return trovate or [(origine, "Documenti")]

def copia(origine, casa=None):
    """copia in «<cartella>/Dal vecchio computer», senza sovrascrivere mai nulla. Restituisce (copiati, non riusciti)"""
    casa = casa or os.path.expanduser("~")
    scelta = os.path.realpath(origine)
    if os.path.realpath(casa) == scelta or os.path.realpath(casa).startswith(scelta.rstrip(os.sep) + os.sep) \
            or scelta.startswith(os.path.realpath(casa) + os.sep):
        raise ValueError("Scegli la cartella sulla chiavetta o sul disco, non una di questo computer.")
    lavori = da_copiare(origine)
    pesa = 0
    elenco = []
    for sorgente, dove in lavori:
        for radice, cartelle, file in os.walk(sorgente):
            cartelle[:] = [c for c in cartelle if not c.startswith(("$", "."))]
            for n in file:
                p = os.path.join(radice, n)
                if os.path.islink(p) or n.lower() in ("desktop.ini", "thumbs.db") or n.startswith("~$"): continue
                try: pesa += os.path.getsize(p)
                except OSError: continue
                elenco.append((p, os.path.join(casa, dove, "Dal vecchio computer", os.path.relpath(p, sorgente))))
    if pesa > shutil.disk_usage(casa).free - 500 * 10**6:
        raise ValueError("Non c'è abbastanza spazio: servono %.1f GB." % (pesa / 10**9))
    fatti = errori = 0
    for da, a in elenco:
        try:
            os.makedirs(os.path.dirname(a), exist_ok=True)
            base, est = os.path.splitext(a); i = 2
            while os.path.exists(a):
                if os.path.getsize(a) == os.path.getsize(da) and int(os.path.getmtime(a)) == int(os.path.getmtime(da)): break
                a = "%s (%d)%s" % (base, i, est); i += 1
            else:
                shutil.copy2(da, a)
            fatti += 1
        except OSError:
            errori += 1
    return fatti, errori

# ---------------------------------------------------------------- impronta e primi passi
def c_e_impronta():
    r = esegui(["busctl", "--system", "call", "net.reactivated.Fprint", "/net/reactivated/Fprint/Manager",
                "net.reactivated.Fprint.Manager", "GetDevices"], secondi=10)
    if not r or r.returncode != 0: return False
    parti = r.stdout.split()
    return len(parti) > 1 and parti[0] == "ao" and parti[1] != "0"

def _file_passi():
    return os.path.join(cartella_config(), "sofios-primi-passi.json")

def passi_fatti():
    try:
        with open(_file_passi()) as f: return set(json.load(f))
    except (OSError, ValueError, TypeError):
        return set()

def segna_passo(nome, fatto):
    s = passi_fatti(); s.add(nome) if fatto else s.discard(nome)
    os.makedirs(cartella_config(), exist_ok=True)
    with open(_file_passi(), "w") as f: json.dump(sorted(s), f)
