"""Parti comuni alle finestre Backup e Ripristino: stile e chiamata all'aiutante da amministratore."""
import json, os
from PyQt6.QtCore import QObject, QProcess
from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

AIUTANTE = os.environ.get("SOFIOS_BACKUP_AIUTANTE", "/usr/local/lib/sofios/backup-aiutante")
STILE = """
QWidget#finestra, QDialog { background: #0b2740; }
QLabel { color: #e6f1ff; font-size: 14px; }
QLabel#titolo { color: #ffffff; font-size: 24px; font-weight: 700; }
QLabel#grande { color: #ffffff; font-size: 16px; font-weight: 700; }
QLabel#piccolo { color: #8fb3d4; font-size: 12px; }
QLabel#avviso { color: #ffd479; font-size: 13px; }
QCheckBox, QRadioButton { color: #e6f1ff; font-size: 14px; spacing: 10px; padding: 2px; }
QLineEdit, QComboBox, QListWidget { background: #12365a; border: 1px solid #1e4f7c; border-radius: 10px; color: #e6f1ff; font-size: 14px; padding: 8px; }
QFrame#scheda { background: #12365a; border-radius: 14px; }
QPushButton { background: #ffd479; color: #0b2740; border: none; border-radius: 10px; padding: 11px 16px; font-size: 14px; font-weight: 700; }
QPushButton#secondario { background: #1e6fa8; color: #ffffff; font-weight: 600; }
QPushButton:disabled { background: #25507c; color: #8fb3d4; }
QProgressBar { background: #12365a; border: 1px solid #1e4f7c; border-radius: 6px; min-height: 12px; max-height: 12px; }
QProgressBar::chunk { background: #ffd479; border-radius: 5px; }
"""

def testo(t, nome=""):
    e = QLabel(t); e.setObjectName(nome); e.setWordWrap(True); return e

def bottone(t, azione, secondario=False):
    b = QPushButton(t)
    if secondario: b.setObjectName("secondario")
    b.clicked.connect(lambda _=False: azione()); return b

def scheda(colonna, *parti):
    f = QFrame(); f.setObjectName("scheda"); v = QVBoxLayout(f); v.setContentsMargins(16, 14, 16, 14); v.setSpacing(6)
    for p in parti: v.addWidget(p)
    colonna.addWidget(f); return f

class Aiutante(QObject):
    """una richiesta per volta, senza bloccare la finestra"""
    def __init__(self, parent):
        super().__init__(parent); self.p = None

    def occupato(self): return self.p is not None

    def chiedi(self, richiesta, fatto, errore, passo=lambda t: None):
        if self.p is not None: errore("Aspetta che finisca quello di prima."); return
        p = self.p = QProcess(self)
        resto = bytearray(); risposta = {}
        def leggi():
            resto.extend(bytes(p.readAllStandardOutput()))
            while b"\n" in resto:
                i = resto.index(b"\n"); riga = bytes(resto[:i]); del resto[:i + 1]
                try: d = json.loads(riga)
                except ValueError: continue
                if "passo" in d: passo(d["passo"])
                else: risposta.update(d)
        def finito(codice, _=None):
            if self.p is not p: return
            leggi(); self.p = None; p.deleteLater()
            if risposta.get("ok"): fatto(risposta.get("dati"))
            else: errore(risposta.get("errore") or "Operazione annullata.")
        p.readyReadStandardOutput.connect(leggi); p.finished.connect(finito)
        p.errorOccurred.connect(lambda e: finito(1) if e == QProcess.ProcessError.FailedToStart else None)
        diretto = os.geteuid() == 0 or "SOFIOS_BACKUP_AIUTANTE" in os.environ
        p.start(AIUTANTE if diretto else "pkexec", [] if diretto else [AIUTANTE])
        p.write((json.dumps(richiesta) + "\n").encode("utf-8"))

    def ferma(self):
        if self.p is not None: self.p.write(b"ferma\n")
