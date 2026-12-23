"""«Non disturbare»: regole (quando è attivo, chi può disturbare) e impostazioni scritte in KDE."""
import json, os, subprocess, datetime as dt

CONFIG = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), "sofios", "non-disturbare.json")
STATO = os.path.join(os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state")), "sofios", "non-disturbare-stato.json")
VUOTA = {"adesso": False, "orario": {"si": False, "dalle": "23:00", "alle": "07:00"}, "persone": [], "applicazioni": []}

def leggi(percorso=None, predefinito=None):
    base = json.loads(json.dumps(VUOTA if predefinito is None else predefinito))
    try:
        with open(percorso or CONFIG, encoding="utf-8") as f:
            base.update(json.load(f))
    except (OSError, ValueError):
        pass
    return base

def salva(dati, percorso=None):
    p = percorso or CONFIG
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".nuovo", "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    os.replace(p + ".nuovo", p)

def minuti(ora):
    h, m = ora.split(":")
    return int(h) * 60 + int(m)

def nella_fascia(ora, dalle, alle):
    """ora, dalle, alle in minuti; la fascia può passare la mezzanotte; dalle == alle: mai"""
    if dalle == alle:
        return False
    return dalle <= ora < alle if dalle < alle else (ora >= dalle or ora < alle)

def attivo(c, quando):
    o = c["orario"]
    return bool(c["adesso"] or (o["si"] and nella_fascia(quando.hour * 60 + quando.minute, minuti(o["dalle"]), minuti(o["alle"]))))

def passa(voce, quando):
    """la persona o l'applicazione può disturbare in questo momento? Senza orario: sempre"""
    if not voce.get("si"):
        return False
    if not voce.get("dalle"):
        return True
    return nella_fascia(quando.hour * 60 + quando.minute, minuti(voce["dalle"]), minuti(voce["alle"]))

def fino_a(c, quando):
    """fino a quando KDE deve restare in «non disturbare»"""
    if c["adesso"]:
        return dt.datetime(quando.year + 1, 1, 1)
    fine = quando.replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(minutes=minuti(c["orario"]["alle"]))
    return fine if fine > quando else fine + dt.timedelta(days=1)

def persona_nel_titolo(c, titolo, quando):
    """nome di una persona scelta (parole intere) scritto nel titolo dell'avviso"""
    parole = " " + " ".join("".join(x if x.isalnum() else " " for x in titolo.casefold()).split()) + " "
    for v in c["persone"]:
        nome = " ".join("".join(x if x.isalnum() else " " for x in v["nome"].casefold()).split())
        if nome and passa(v, quando) and f" {nome} " in parole:
            return v["nome"]
    return None

def _kde(*argomenti):
    subprocess.run(["kwriteconfig6", "--notify", "--file", "plasmanotifyrc", *argomenti], timeout=10, check=False)

def applica(c, quando):
    """scrive in KDE solo ciò che è cambiato, e toglie solo ciò che avevamo messo noi"""
    stato = leggi(STATO, {"fino": None, "app": []})
    acceso = attivo(c, quando)
    fino = None
    if acceso:
        f = fino_a(c, quando)
        fino = f"{f.year},{f.month},{f.day},{f.hour},{f.minute},0"
    if fino != stato["fino"]:
        if fino:
            _kde("--group", "DoNotDisturb", "--key", "Until", fino)
        else:
            _kde("--group", "DoNotDisturb", "--key", "Until", "--delete", "")
    app = sorted(a["id"] for a in c["applicazioni"] if passa(a, quando)) if acceso else []
    for i in app:
        if i not in stato["app"]:
            _kde("--group", "Applications", "--group", i, "--key", "ShowPopupsInDndMode", "true")
    for i in stato["app"]:
        if i not in app:
            _kde("--group", "Applications", "--group", i, "--key", "ShowPopupsInDndMode", "--delete", "")
    nuovo = {"fino": fino, "app": app}
    if nuovo != {"fino": stato["fino"], "app": stato["app"]}:
        salva(nuovo, STATO)
    return acceso
