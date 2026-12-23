"""Appunti tra i tuoi dispositivi (Luca, 22/12). Partono solo col tasto, mai da soli: negli appunti passano anche le password.
Un solo file in SofiOS/Impostazioni, che la sincronizzazione porta sugli altri; dopo averlo preso non resta in giro."""
import json, os, time
import cartella_sofios as CS

LIMITE = 100_000      # caratteri

def file():
    return os.path.join(CS.BASE, "Impostazioni", "appunti.json")

def manda(testo, da):
    """False se non c'e' niente da mandare o e' troppo lungo"""
    if not testo.strip() or len(testo) > LIMITE:
        return False
    os.makedirs(os.path.dirname(file()), exist_ok=True)
    with open(file() + ".tmp", "w", encoding="utf-8") as h:
        json.dump({"testo": testo, "da": da, "quando": int(time.time())}, h, ensure_ascii=False)
    os.replace(file() + ".tmp", file())
    return True

def prendi():
    """(testo, da) dell'ultimo arrivato, oppure None"""
    try:
        with open(file(), encoding="utf-8") as h:
            d = json.load(h)
        return (str(d["testo"]), str(d.get("da", ""))) if d["testo"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None
