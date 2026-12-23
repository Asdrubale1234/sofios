"""Finestre per i PDF gia' fatti: pagine in miniatura e firma."""
import os, tempfile
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QIcon, QPixmap, QTransform
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QListView, QFileDialog,
                             QComboBox, QSpinBox)
import pdf_pagine as P
from backup_ui import bottone

class Pagine(QDialog):
    def __init__(self, genitore, f):
        super().__init__(genitore); self.f = f; self.fatto = None
        self.setWindowTitle("Sistema le pagine"); self.setStyleSheet(genitore.styleSheet()); self.resize(640, 560)
        v = QVBoxLayout(self)
        v.addWidget(QLabel("Trascina le pagine per cambiare l'ordine."))
        self.l = QListWidget(); self.l.setViewMode(QListView.ViewMode.IconMode); self.l.setIconSize(QSize(150, 150))
        self.l.setDragDropMode(QListWidget.DragDropMode.InternalMove); self.l.setResizeMode(QListView.ResizeMode.Adjust)
        self.l.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection); v.addWidget(self.l, 1)
        self.tmp = tempfile.TemporaryDirectory()
        for n, m in enumerate(P.miniature(f, self.tmp.name), 1):
            it = QListWidgetItem(QIcon(m), str(n)); it.setData(Qt.ItemDataRole.UserRole, (n, 0, m)); self.l.addItem(it)
        r = QHBoxLayout()
        r.addWidget(bottone("Gira", self.gira, True)); r.addWidget(bottone("Togli", self.togli, True))
        r.addWidget(bottone("Salva solo le scelte", lambda: self.salva(True), True)); r.addWidget(bottone("Salva", lambda: self.salva(False)))
        v.addLayout(r); self.msg = QLabel(""); self.msg.setWordWrap(True); v.addWidget(self.msg)

    def gira(self):
        for it in self.l.selectedItems():
            n, g, m = it.data(Qt.ItemDataRole.UserRole); g = (g + 90) % 360
            it.setData(Qt.ItemDataRole.UserRole, (n, g, m)); it.setIcon(QIcon(QPixmap(m).transformed(QTransform().rotate(g))))

    def togli(self):
        for it in self.l.selectedItems():
            self.l.takeItem(self.l.row(it))

    def salva(self, solo):
        voci = [self.l.item(i) for i in range(self.l.count())]
        if solo:
            voci = [x for x in voci if x.isSelected()]
            if not voci: self.msg.setText("Scegli prima le pagine."); return
        try:
            self.fatto = P.componi(self.f, [x.data(Qt.ItemDataRole.UserRole)[:2] for x in voci], "estratto" if solo else "modificato")
        except RuntimeError as e:
            self.msg.setText(str(e).capitalize() + "."); return
        self.accept()

class Firma(QDialog):
    def __init__(self, genitore, f):
        super().__init__(genitore); self.f = f; self.fatto = None
        self.setWindowTitle("Firma il PDF"); self.setStyleSheet(genitore.styleSheet()); self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        spiega = QLabel("Firma con una penna scura su un foglio bianco, fai una foto e sceglila. Si fa una volta sola.\n"
                        "Attenzione: è l'immagine della tua firma, non una firma digitale con valore legale.")
        spiega.setWordWrap(True); v.addWidget(spiega)
        self.vedi = QLabel(); v.addWidget(self.vedi)
        v.addWidget(bottone("Scegli la foto della firma", self.foto, True))
        r = QHBoxLayout(); r.addWidget(QLabel("Pagina"))
        self.pagina = QSpinBox(); n = len(P.misure(f)); self.pagina.setRange(1, max(1, n)); self.pagina.setValue(n); r.addWidget(self.pagina)
        r.addWidget(QLabel("in basso a")); self.posto = QComboBox(); self.posto.addItems(["destra", "centro", "sinistra"]); r.addWidget(self.posto); r.addStretch(1); v.addLayout(r)
        v.addWidget(bottone("Metti la firma", self.metti)); self.msg = QLabel(""); self.msg.setWordWrap(True); v.addWidget(self.msg)
        self.mostra()

    def mostra(self):
        p = QPixmap(P.FIRMA)
        if not p.isNull(): self.vedi.setPixmap(p.scaledToWidth(220, Qt.TransformationMode.SmoothTransformation))

    def foto(self):
        f = QFileDialog.getOpenFileName(self, "Foto della firma", os.path.expanduser("~"), "Foto (*.jpg *.jpeg *.png *.heic *.webp)")[0]
        if not f: return
        try: P.salva_firma(f); self.mostra(); self.msg.setText("Firma salvata.")
        except (RuntimeError, OSError) as e: self.msg.setText(str(e).capitalize() + ".")

    def metti(self):
        try: self.fatto = P.firma(self.f, self.pagina.value(), self.posto.currentText())
        except (RuntimeError, OSError) as e: self.msg.setText(str(e).capitalize() + "."); return
        self.accept()
