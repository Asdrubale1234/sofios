#!/usr/bin/env python3
"""Rimpicciolire, sistemare le pagine e firmare un PDF (servono qpdf, poppler-utils e, per rimpicciolire, ghostscript)."""
import os, shutil, sys, tempfile
sys.dont_write_bytecode = True
os.environ["QT_QPA_PLATFORM"] = "offscreen"
T = tempfile.mkdtemp(); os.environ["XDG_DATA_HOME"] = T
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "live/config/includes.chroot_after_packages/usr/local/lib/sofios"))
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPdfWriter, QPainter, QImage, QColor, QPageSize
from PyQt6.QtCore import QRect
app = QApplication([])
import pdf_pagine as P
errori = 0
def ok(cosa, vero):
    global errori
    print(("ok  " if vero else "NO  ") + cosa); errori += 0 if vero else 1
f = T + "/prova.pdf"
w = QPdfWriter(f); w.setPageSize(QPageSize(QPageSize.PageSizeId.A4)); p = QPainter(w)
for i in range(3):
    if i: w.newPage()
    p.drawText(1000, 1000 + i * 500, "pagina %d" % (i + 1))
p.end()
ok("tre pagine", len(P.misure(f)) == 3)
d = tempfile.mkdtemp(); ok("miniature", len(P.miniature(f, d)) == 3)
o = P.componi(f, [(3, 0), (1, 90)])
m = P.misure(o); ok("riordinate, tolta e girata", len(m) == 2 and m[1][0] > m[1][1] and m[0][0] < m[0][1])
ok("l'originale resta", len(P.misure(f)) == 3)
foto = T + "/foto.png"; im = QImage(400, 300, QImage.Format.Format_RGB32); im.fill(QColor("white")); p = QPainter(im); p.fillRect(QRect(100, 100, 150, 40), QColor("#102040")); p.end(); im.save(foto)
P.salva_firma(foto); s = QImage(P.FIRMA); ok("firma ritagliata", s.width() == 150 and s.height() == 40)
firmato = P.firma(f, 3); ok("firmato", os.path.exists(firmato) and len(P.misure(firmato)) == 3)
r = tempfile.mkdtemp(); pg = QImage(P.miniature(firmato, r, 600)[2])
ok("la firma si vede in basso a destra", any(QColor(pg.pixel(x, y)).blue() < 120 for x in range(pg.width() * 2 // 3, pg.width(), 3) for y in range(pg.height() * 3 // 4, pg.height(), 3)))
if shutil.which("gs"):
    try: out, prima, dopo = P.rimpicciolisci(f); ok("rimpicciolito", os.path.getsize(out) < os.path.getsize(f))
    except RuntimeError as e: ok("gia' leggero: lo dice", "leggero" in str(e))
else:
    print("-- ghostscript non c'e': rimpicciolire non provato")
print("errori:", errori); sys.exit(1 if errori else 0)
