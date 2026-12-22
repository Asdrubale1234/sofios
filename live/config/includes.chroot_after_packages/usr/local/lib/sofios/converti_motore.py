"""Convertitore PDF: la parte senza finestra. Non sovrascrive mai un file che esiste già."""
import os, shutil, subprocess, tempfile
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QImageReader, QPainter, QPageLayout, QPageSize, QPdfWriter

DOCUMENTI = ("docx", "doc", "odt", "rtf", "txt", "xlsx", "xls", "ods", "csv", "html", "htm")
PRESENTAZIONI = ("pptx", "ppt", "odp")
IMMAGINI = tuple(sorted({bytes(f).decode().lower() for f in QImageReader.supportedImageFormats()} - {"pdf"}))

def estensione(f): return os.path.splitext(f)[1][1:].lower()

def accettato(f): return estensione(f) in DOCUMENTI + PRESENTAZIONI + IMMAGINI + ("pdf",)

def libero(cartella, nome):
    base = os.path.join(cartella, nome); p = base + ".pdf"; n = 2
    while os.path.exists(p): p = "%s (%d).pdf" % (base, n); n += 1
    return p

def _immagine(src, out):
    r = QImageReader(src); r.setAutoTransform(True)             # le foto del telefono restano dritte
    img = r.read()
    if img.isNull(): raise RuntimeError("immagine che non riesco a leggere")
    w = QPdfWriter(out); w.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    if img.width() > img.height(): w.setPageOrientation(QPageLayout.Orientation.Landscape)
    p = QPainter(w); s = img.size().scaled(w.width(), w.height(), Qt.AspectRatioMode.KeepAspectRatio)
    p.drawImage(QRect((w.width() - s.width()) // 2, (w.height() - s.height()) // 2, s.width(), s.height()), img); p.end()

def _documento(src, tmp):
    fuori = tempfile.mkdtemp(dir=tmp)
    # profilo a parte: funziona anche se LibreOffice è già aperto
    r = subprocess.run(["soffice", "-env:UserInstallation=file://" + os.path.join(tmp, "profilo"), "--headless",
                        "--convert-to", "pdf", "--outdir", fuori, os.path.abspath(src)], capture_output=True, timeout=300)
    fatti = os.listdir(fuori)
    if r.returncode or not fatti:
        if estensione(src) in PRESENTAZIONI: raise RuntimeError("per le presentazioni manca un componente")
        raise RuntimeError("LibreOffice non riesce a convertirlo")
    return os.path.join(fuori, fatti[0])

def _come_pdf(src, tmp):
    e = estensione(src)
    if e == "pdf": return src
    if e in IMMAGINI:
        out = os.path.join(tempfile.mkdtemp(dir=tmp), "immagine.pdf"); _immagine(src, out); return out
    if e in DOCUMENTI + PRESENTAZIONI: return _documento(src, tmp)
    raise RuntimeError("tipo di file non previsto")

def converti(files, cartella=None, unisci=False, passo=lambda t: None):
    """ritorna (pdf creati, errori). cartella=None: accanto al file (se unisco, accanto al primo)."""
    fatti, errori, pezzi = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            nome = os.path.basename(f); passo("Converto %s…" % nome)
            try:
                if estensione(f) == "pdf" and not unisci: raise RuntimeError("è già un PDF")
                pdf = _come_pdf(f, tmp)
                if unisci: pezzi.append(pdf)
                else:
                    out = libero(cartella or os.path.dirname(os.path.abspath(f)), os.path.splitext(nome)[0])
                    shutil.copyfile(pdf, out); fatti.append(out)
            except Exception as ex:
                errori.append("%s: %s" % (nome, ex))
        if unisci and pezzi and not errori:                      # un PDF a metà sarebbe peggio di niente
            passo("Unisco i PDF…")
            out = libero(cartella or os.path.dirname(os.path.abspath(files[0])), "PDF unito")
            if len(pezzi) == 1: shutil.copyfile(pezzi[0], out); fatti.append(out)
            else:
                r = subprocess.run(["pdfunite"] + [os.path.abspath(p) for p in pezzi] + [out], capture_output=True)
                if r.returncode == 0: fatti.append(out)
                else:
                    if os.path.exists(out): os.remove(out)
                    errori.append("Non riesco a unirli: forse un PDF è protetto o rovinato.")
    return fatti, errori
