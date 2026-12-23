"""«Manda al tablet»: il file va nella cartella sincronizzata SofiOS/File e li' resta aggiornato quando lo si modifica sul computer."""
import filecmp, json, os, shutil
import cartella_sofios as CS

ELENCO = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "sofios", "mandati.json")

def _leggi():
    try:
        with open(ELENCO, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def _scrivi(v):
    os.makedirs(os.path.dirname(ELENCO), exist_ok=True)
    with open(ELENCO + ".tmp", "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False)
    os.replace(ELENCO + ".tmp", ELENCO)

def _cartella():
    d = os.path.join(CS.BASE, "File")
    os.makedirs(d, exist_ok=True)
    return d

def _copia(da, a):
    shutil.copy2(da, a + ".tmp")
    os.replace(a + ".tmp", a)

def manda(f):
    """copia il file e lo ricorda; restituisce dove e' finito"""
    f = os.path.abspath(f)
    if not os.path.isfile(f):
        raise ValueError("si possono mandare solo i file, non le cartelle")
    d = _cartella()
    if f.startswith(d + os.sep):
        return f                                    # e' gia' tra quelli sincronizzati
    v = _leggi()
    dest = v.get(f)
    if not dest:
        base, est = os.path.splitext(os.path.basename(f))
        dest, n = os.path.join(d, base + est), 1
        while os.path.exists(dest) and not filecmp.cmp(f, dest, shallow=False):
            n += 1
            dest = os.path.join(d, "%s (%d)%s" % (base, n, est))
    _copia(f, dest)
    v[f] = dest
    _scrivi(v)
    return dest

def aggiorna():
    """ricopia i file cambiati sul computer. Se sul tablet il file e' stato tolto, si smette di mandarlo."""
    v, fatti = _leggi(), []
    cambiato = False
    for f, dest in list(v.items()):
        if not os.path.exists(dest):
            del v[f]; cambiato = True
            continue
        if not os.path.isfile(f):
            continue                                # spostato o su un disco staccato: non si tocca niente
        a, b = os.stat(f), os.stat(dest)
        if a.st_mtime > b.st_mtime + 1:
            _copia(f, dest)
            fatti.append(dest)
    if cambiato:
        _scrivi(v)
    return fatti
