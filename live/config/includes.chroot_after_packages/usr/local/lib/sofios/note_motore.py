"""Parti delle Note senza finestra: fissate, cestino (30 giorni), versioni di prima, caselle e promemoria."""
import json, os, shutil, time

GIORNI = 30
MASSIMO_VERSIONI = 20
OGNI = 600                                   # una versione di prima al massimo ogni 10 minuti

def _leggi(cartella, nome, vuoto):
    try:
        with open(os.path.join(cartella, nome), encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, type(vuoto)) else vuoto
    except (OSError, ValueError):
        return vuoto

def _scrivi(cartella, nome, v):
    p = os.path.join(cartella, nome)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)

def fissate(cartella):
    return set(_leggi(cartella, ".fissate.json", []))

def fissa(cartella, nome, si):
    v = fissate(cartella)
    v.add(nome) if si else v.discard(nome)
    _scrivi(cartella, ".fissate.json", sorted(v))

def _libero(cartella, nome):
    base, est = os.path.splitext(nome)
    p, n = os.path.join(cartella, nome), 1
    while os.path.exists(p):
        n += 1
        p = os.path.join(cartella, "%s-%d%s" % (base, n, est))
    return p

def nel_cestino(cartella, percorso):
    d = os.path.join(cartella, ".cestino")
    os.makedirs(d, exist_ok=True)
    dest = _libero(d, os.path.basename(percorso))
    shutil.move(percorso, dest)
    os.utime(dest)                           # la data del file diventa la data di eliminazione
    return dest

def cestino(cartella):
    d = os.path.join(cartella, ".cestino")
    if not os.path.isdir(d):
        return []
    f = [os.path.join(d, n) for n in os.listdir(d) if n.endswith(".txt")]
    return sorted(f, key=os.path.getmtime, reverse=True)

def ripristina(cartella, percorso):
    dest = _libero(cartella, os.path.basename(percorso))
    shutil.move(percorso, dest)
    return dest

def svuota_vecchie(cartella, ora=None):
    ora = ora or time.time()
    tolte = 0
    for p in cestino(cartella):
        if ora - os.path.getmtime(p) > GIORNI * 86400:
            os.remove(p)
            tolte += 1
    return tolte

def _dir_versioni(cartella, percorso):
    return os.path.join(cartella, ".versioni", os.path.basename(percorso)[:-4])

def versioni(cartella, percorso):
    """[(quando, file)] dalla piu' recente"""
    d = _dir_versioni(cartella, percorso)
    if not os.path.isdir(d):
        return []
    v = [(int(n[:-4]), os.path.join(d, n)) for n in os.listdir(d) if n.endswith(".txt") and n[:-4].isdigit()]
    return sorted(v, reverse=True)

def conserva_versione(cartella, percorso, testo, ora=None, subito=False):
    """mette da parte il testo com'era, prima che venga cambiato"""
    ora = int(ora or time.time())
    if not testo.strip():
        return False
    v = versioni(cartella, percorso)
    if v:
        try:
            with open(v[0][1], encoding="utf-8") as f:
                if f.read() == testo:
                    return False
        except OSError:
            pass
        if not subito and ora - v[0][0] < OGNI:
            return False
    d = _dir_versioni(cartella, percorso)
    os.makedirs(d, exist_ok=True)
    while os.path.exists(os.path.join(d, "%d.txt" % ora)):
        ora += 1
    with open(os.path.join(d, "%d.txt" % ora), "w", encoding="utf-8") as f:
        f.write(testo)
    for _, p in versioni(cartella, percorso)[MASSIMO_VERSIONI:]:
        os.remove(p)
    return True

VUOTA, PIENA = "☐ ", "☑ "

def casella(riga):
    """una riga normale diventa una casella, una casella torna riga normale"""
    return riga[len(VUOTA):] if riga.startswith((VUOTA, PIENA)) else VUOTA + riga

def spunta(riga):
    if riga.startswith(VUOTA):
        return PIENA + riga[len(VUOTA):]
    if riga.startswith(PIENA):
        return VUOTA + riga[len(PIENA):]
    return riga

def promemoria(cartella):
    return _leggi(cartella, ".promemoria.json", {})

def metti_promemoria(cartella, nome, quando):
    v = promemoria(cartella)
    if quando:
        v[nome] = int(quando)
    else:
        v.pop(nome, None)
    _scrivi(cartella, ".promemoria.json", v)

def scaduti(cartella, ora=None):
    """i promemoria arrivati: [(nome, titolo)]; li toglie dall'elenco"""
    ora = ora or time.time()
    v, fuori = promemoria(cartella), []
    for nome, quando in list(v.items()):
        if quando > ora:
            continue
        del v[nome]
        try:
            with open(os.path.join(cartella, nome), encoding="utf-8") as f:
                titolo = next((r.strip() for r in f if r.strip()), "Nota")
        except OSError:
            continue
        fuori.append((nome, titolo[:80]))
    _scrivi(cartella, ".promemoria.json", v)
    return fuori
