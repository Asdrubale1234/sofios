"""Preferiti del browser uguali sui computer. Ogni computer scrive il suo file in SofiOS/Impostazioni/preferiti:
{chiave: [presente, quando, titolo]}; per ogni preferito vince la notizia piu' recente."""
import json, os, time
import impostazioni_sync as S

def chiave(x):
    return json.dumps([x["c"], x["u"]], ensure_ascii=False)

def _tutti():
    d = os.path.join(S.cartella(), "preferiti"); fuori = {}
    try: nomi = os.listdir(d)
    except OSError: return fuori
    for n in nomi:
        if n.endswith(".json"):
            for k, v in (S._leggi(os.path.join(d, n)) or {}).items():
                if k not in fuori or v[1] > fuori[k][1]: fuori[k] = v
    return fuori

def allinea(elenco, dispositivo, adesso=None):
    """elenco = [{c: [cartelle], u: indirizzo, t: titolo}] di questo browser; restituisce (da aggiungere, da togliere)"""
    adesso = adesso or time.time()
    nome = "".join(c for c in dispositivo if c.isalnum() or c in " -_") or "computer"
    mio_file = os.path.join(S.cartella(), "preferiti", nome + ".json")
    visti_file = os.path.join(S.P.cartella_config(), "sofios", "preferiti-visti.json")
    mio, visti, noti = S._leggi(mio_file) or {}, S._leggi(visti_file), _tutti()
    qui = {chiave(x): x for x in elenco}
    for k, x in qui.items():
        nuovo_qui = visti is not None and k not in visti
        if k not in noti or (nuovo_qui and not noti[k][0]):
            mio[k] = noti[k] = [True, adesso, x.get("t", "")]
    tolti = [k for k in visti or [] if k not in qui]
    # profilo del browser azzerato: non si cancella tutto anche sugli altri computer
    if not (len(tolti) > 20 and len(tolti) > len(visti) / 2):
        for k in tolti:
            mio[k] = noti[k] = [False, adesso, noti.get(k, [0, 0, ""])[2]]
    aggiungi, togli = [], []
    for k, (presente, _, titolo) in noti.items():
        c, u = json.loads(k)
        if presente and k not in qui: aggiungi.append({"c": c, "u": u, "t": titolo})
        elif not presente and k in qui: togli.append({"c": c, "u": u})
    S._scrivi(mio_file, mio)
    # si ricorda solo cio' che c'e' davvero nel browser: se un'aggiunta fallisce non diventa una cancellazione
    S._scrivi(visti_file, sorted(k for k in qui if noti.get(k, [True])[0]))
    return aggiungi, togli
