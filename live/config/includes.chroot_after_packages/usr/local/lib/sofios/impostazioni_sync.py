"""Le impostazioni uguali sui tuoi computer (Luca, 23/12). Un file per voce in SofiOS/Impostazioni: vince l'ultima modifica.
Per ogni voce si ricorda l'ultimo valore visto qui: se qui e' cambiato si pubblica, altrimenti si applica quello arrivato."""
import json, os
import benvenuto_passi as P, cartella_sofios as CS, luma

def cartella():
    return os.path.join(CS.BASE, "Impostazioni")

def _visti():
    return os.path.join(P.cartella_config(), "sofios", "impostazioni-viste.json")

def _leggi(f):
    try:
        with open(f, encoding="utf-8") as h: return json.load(h)
    except (OSError, ValueError): return None

def _scrivi(f, v):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp", "w", encoding="utf-8") as h: json.dump(v, h, ensure_ascii=False)
    os.replace(f + ".tmp", f)

def leggi_tema():
    orari = P.tema_auto()
    if orari: return ["auto"] + list(orari)
    r = P.esegui(["kreadconfig6", "--file", "kdeglobals", "--group", "KDE", "--key", "LookAndFeelPackage"])
    return next(([n] for n, pacchetto in P.TEMI.items() if r and r.stdout.strip() == pacchetto), None)

def applica_tema(v):
    P.scegli_tema(*v)

def leggi_grandezza():
    return P.grandezza()

# (nome, come si legge qui, come si applica qui)
VOCI = (("tema", leggi_tema, applica_tema),
        ("scritte", leggi_grandezza, P.imposta_grandezza),
        ("luma", luma.attiva, luma.salva_attiva))

def allinea(voci=None):
    """restituisce i nomi delle voci applicate perche' arrivate da un altro computer"""
    visti, applicate = _leggi(_visti()) or {}, []
    for nome, leggi, applica in voci or VOCI:
        f = os.path.join(cartella(), nome + ".json")
        qui, fuori = leggi(), _leggi(f)
        if nome in visti and qui is not None and qui != visti[nome]:
            _scrivi(f, qui); visti[nome] = qui                  # cambiata qui
        elif fuori is not None and fuori != qui:
            applica(fuori); visti[nome] = fuori; applicate.append(nome)
        elif qui is not None:
            if fuori is None: _scrivi(f, qui)
            visti[nome] = qui
    _scrivi(_visti(), visti)
    return applicate

# ---------------------------------------------------------------- scorciatoie
# KDE riscrive il suo file mentre gira: quello che arriva si mette da parte e si applica al prossimo accesso.
def _file_scorciatoie():
    return os.path.join(P.cartella_config(), "kglobalshortcutsrc")

def _da_applicare():
    return os.path.join(P.cartella_config(), "sofios", "scorciatoie-da-applicare.json")

def leggi_scorciatoie():
    """{"[gruppo]\\nchiave": valore}"""
    fuori, gruppo = {}, ""
    try:
        with open(_file_scorciatoie(), encoding="utf-8") as f:
            for riga in f.read().splitlines():
                if riga.startswith("["): gruppo = riga
                elif "=" in riga and gruppo:
                    k, v = riga.split("=", 1)
                    if not k.startswith("_k_"): fuori[gruppo + "\n" + k] = v
    except OSError: pass
    return fuori

def allinea_scorciatoie():
    if os.path.exists(_da_applicare()): return        # aspetta il prossimo accesso
    f = os.path.join(cartella(), "scorciatoie.json")
    qui, fuori, visti = leggi_scorciatoie(), _leggi(f), _leggi(_visti()) or {}
    if not qui: return
    prima = visti.get("scorciatoie")
    cambiate = {k: v for k, v in qui.items() if prima is not None and prima.get(k) != v}
    tutte = dict(qui if fuori is None else fuori, **cambiate)
    da = {k: v for k, v in tutte.items() if qui.get(k) != v}
    if tutte != fuori: _scrivi(f, tutte)
    if da: _scrivi(_da_applicare(), da)
    visti["scorciatoie"] = dict(qui, **da); _scrivi(_visti(), visti)

def applica_scorciatoie():
    """all'accesso, prima che parta KDE"""
    da = _leggi(_da_applicare())
    if not da: return
    try:
        with open(_file_scorciatoie(), encoding="utf-8") as f: righe = f.read().splitlines()
    except OSError: righe = []
    da = dict(da); gruppo = ""; nuove = []
    def resto(g):
        for k in [k for k in da if k.split("\n")[0] == g]:
            nuove.append(k.split("\n", 1)[1] + "=" + da.pop(k))
    for riga in righe:
        if riga.startswith("["): resto(gruppo); gruppo = riga
        elif "=" in riga:
            k = gruppo + "\n" + riga.split("=", 1)[0]
            if k in da: riga = riga.split("=", 1)[0] + "=" + da.pop(k)
        nuove.append(riga)
    resto(gruppo)
    while da:
        g = next(iter(da)).split("\n")[0]; nuove.append(g); resto(g)
    with open(_file_scorciatoie() + ".tmp", "w", encoding="utf-8") as f: f.write("\n".join(nuove) + "\n")
    os.replace(_file_scorciatoie() + ".tmp", _file_scorciatoie()); os.remove(_da_applicare())

# ---------------------------------------------------------------- programmi
def pubblica_programmi(miei, dispositivo):
    """ogni computer scrive il suo elenco"""
    nome = "".join(c for c in dispositivo if c.isalnum() or c in " -_") or "computer"
    f = os.path.join(cartella(), "programmi-%s.json" % nome)
    if _leggi(f) != miei: _scrivi(f, miei)

def programmi_altrove(miei):
    """i programmi degli altri computer che qui non ci sono. Non si installano da soli."""
    fuori = {}
    try: nomi = sorted(os.listdir(cartella()))
    except OSError: return []
    for n in nomi:
        if n.startswith("programmi-") and n.endswith(".json"):
            for p, app in (_leggi(os.path.join(cartella(), n)) or {}).items():
                if p not in miei: fuori[p] = app
    return sorted(fuori.values(), key=lambda a: (a.get("nome") or "").lower())
