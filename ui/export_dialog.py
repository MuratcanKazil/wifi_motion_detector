"""
Dışa Aktarma Diyalogu
"""

import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFileDialog, QFrame, QCheckBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from core.exporter import DataExporter


class ExportDialog(QDialog):

    def __init__(self, engine, last_data: dict, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.last_data = last_data
        self.exporter = DataExporter(os.path.expanduser("~/Desktop"))
        self.setWindowTitle("Veriyi Dışa Aktar")
        self.setModal(True)
        self.resize(420, 300)
        self.setStyleSheet("""
            QDialog { background: #0d1117; color: #c9d1d9; }
            QLabel { color: #c9d1d9; }
            QLineEdit {
                background: #161b22; color: #c9d1d9;
                border: 1px solid #30363d; border-radius: 6px;
                padding: 6px 10px; font-size: 12px;
            }
            QPushButton {
                background: #21262d; color: #c9d1d9;
                border: 1px solid #30363d; border-radius: 6px;
                padding: 8px 16px; font-size: 12px;
            }
            QPushButton:hover { background: #30363d; }
            QPushButton#exportBtn {
                background: #1f6feb; color: white;
                border-color: #388bfd44;
            }
            QPushButton#exportBtn:hover { background: #388bfd; }
            QCheckBox { color: #c9d1d9; }
            QCheckBox::indicator { width: 14px; height: 14px; }
        """)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        title = QLabel("📥  Veriyi Dışa Aktar")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #f0f6fc;")
        layout.addWidget(title)

        # Kayıt dizini
        dir_row = QHBoxLayout()
        dir_lbl = QLabel("Dizin:")
        dir_lbl.setFixedWidth(60)
        dir_row.addWidget(dir_lbl)

        self.dir_edit = QLineEdit(os.path.expanduser("~/Desktop"))
        dir_row.addWidget(self.dir_edit)

        browse_btn = QPushButton("…")
        browse_btn.setFixedWidth(34)
        browse_btn.clicked.connect(self._browse)
        dir_row.addWidget(browse_btn)
        layout.addLayout(dir_row)

        # Format seçenekleri
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #21262d;")
        layout.addWidget(sep)

        fmt_lbl = QLabel("Format:")
        fmt_lbl.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
        layout.addWidget(fmt_lbl)

        self.csv_check = QCheckBox("CSV — Zaman serisi (RSSI, EMA, Varyans)")
        self.csv_check.setChecked(True)
        layout.addWidget(self.csv_check)

        self.json_check = QCheckBox("JSON — Anlık durum + Parmak izi profilleri")
        self.json_check.setChecked(True)
        layout.addWidget(self.json_check)

        layout.addStretch()

        # Bilgi
        samples = len(self.last_data.get("raw_history", []))
        info = QLabel(f"ℹ  {samples:,} veri noktası aktarılacak.")
        info.setStyleSheet("color: #8b949e; font-size: 11px;")
        layout.addWidget(info)

        # Butonlar
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("İptal")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        export_btn = QPushButton("💾  Dışa Aktar")
        export_btn.setObjectName("exportBtn")
        export_btn.clicked.connect(self._do_export)
        btn_row.addWidget(export_btn)

        layout.addLayout(btn_row)

    def _browse(self):
        path = QFileDialog.getExistingDirectory(self, "Klasör Seç", self.dir_edit.text())
        if path:
            self.dir_edit.setText(path)

    def _do_export(self):
        directory = self.dir_edit.text()
        self.exporter.output_dir = directory
        saved = []

        d = self.last_data
        if self.csv_check.isChecked():
            path = self.exporter.export_csv(
                d.get("time_history", []),
                d.get("raw_history", []),
                d.get("ema_history", []),
                d.get("variance_history", []),
            )
            saved.append(path)

        if self.json_check.isChecked():
            fingerprints = self.engine.classifier.get_fingerprint_summary()
            path = self.exporter.export_json(d, fingerprints)
            saved.append(path)

        if saved:
            msg = "✓ Kaydedildi:\n" + "\n".join(f"  {p}" for p in saved)
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Dışa Aktarma Başarılı", msg)
        self.accept()
