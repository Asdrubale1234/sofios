"""Assistenti online: quali sono nel menu, toglierli, il preferito e l'avviso sulla privacy (una volta sola)."""
import os

AVVISO = ("Quello che scrivi a un assistente online viene inviato al servizio che scegli.\n\n"
          "Non scrivere password, documenti o dati di altre persone. Questo avviso compare solo questa volta.")
SISTEMA = os.environ.get("SOFIOS_APPLICAZIONI", "/usr/share/applications")

def _dati():
    return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")

def _config(nome):
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), nome)

def voce(chiave):
    return os.path.join(_dati(), "applications", "sofios-web-%s.desktop" % chiave)

def _sistema(chiave):
    return os.path.join(SISTEMA, "sofios-web-%s.desktop" % chiave)

def _leggi(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None

def file_voce(chiave):
    """il collegamento che vale: quello dell'utente copre quello di sistema; None se non c'e' o e' stato tolto"""
    for p in (voce(chiave), _sistema(chiave)):
        t = _leggi(p)
        if t is not None:
            return None if "\nHidden=true" in t else p
    return None

def presente(chiave):
    return file_voce(chiave) is not None

def togli(chiave):
    if os.path.exists(_sistema(chiave)):               # messo dall'installazione: si nasconde per questo utente
        os.makedirs(os.path.dirname(voce(chiave)), exist_ok=True)
        with open(voce(chiave), "w", encoding="utf-8") as f:
            f.write("[Desktop Entry]\nType=Application\nName=%s\nHidden=true\n" % chiave)
    elif os.path.exists(voce(chiave)):
        os.remove(voce(chiave))
    if preferito() == chiave:
        scegli_preferito("")

def preferito():
    return (_leggi(_config("sofios-assistente-preferito")) or "").strip()

def scegli_preferito(chiave):
    os.makedirs(os.path.dirname(_config("x")), exist_ok=True)
    with open(_config("sofios-assistente-preferito"), "w", encoding="utf-8") as f:
        f.write(chiave)

def avvisato():
    return os.path.exists(_config("sofios-assistente-avviso"))

def segna_avvisato():
    os.makedirs(os.path.dirname(_config("x")), exist_ok=True)
    open(_config("sofios-assistente-avviso"), "w").close()
