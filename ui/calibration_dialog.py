"""
Kalibrasyon Diyalogu
Her oda için RSSI parmak izi oluşturur
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QFrame, QWidget, QScrollArea
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QFont, QColor

from core.fingerprint import ROOMS, ROOM_COLORS, ROOM_ICONS


class CalibrationDialog(QDialog):
    
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.setWindowTitle("Oda Kalibrasyonu")
        self.setModal(True)
        self.resize(480, 500)
        self.setStyleSheet("""
            QDialog {
                background: #0d1117;
                color: #c9d1d9;
            }
            QLabel { color: #c9d1d9; }
            QPushButton {
                background: #21262d;
                color: #c9d1d9;
                border: 1px solid #30363d;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: #30363d;
                border-color: #58a6ff;
            }
            QPushButton:disabled {
                background: #161b22;
                color: #484f58;
            }
            QProgressBar {
                background: #21262d;
                border: 1px solid #30363d;
                border-radius: 4px;
                height: 10px;
                text-align: center;
            }
            QProgressBar::chunk {
                background: #3fb950;
                border-radius: 3px;
            }
        """)
        
        self._current_room = None
        self._calibrating = False
        self._prog_timer = QTimer(self)
        self._prog_timer.timeout.connect(self._check_progress)
        
        self._setup_ui()
        self._refresh_status()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Başlık
        title = QLabel("📡  Oda Kalibrasyonu")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #f0f6fc;")
        layout.addWidget(title)
        
        desc = QLabel(
            "Her oda için Wi-Fi sinyal parmak izi oluşturmak üzere,\n"
            "kalibre etmek istediğiniz odada bekleyin ve butona basın.\n"
            "Her kalibrasyon ~3 saniye sürer."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #8b949e; font-size: 11px;")
        layout.addWidget(desc)
        
        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #21262d;")
        layout.addWidget(sep)
        
        # Oda listesi
        self._room_rows = {}
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        rooms_widget = QWidget()
        rooms_layout = QVBoxLayout(rooms_widget)
        rooms_layout.setSpacing(8)
        rooms_layout.setContentsMargins(0, 0, 0, 0)
        
        for room in ROOMS:
            row = self._build_room_row(room)
            self._room_rows[room] = row
            rooms_layout.addWidget(row["widget"])
        
        rooms_layout.addStretch()
        scroll.setWidget(rooms_widget)
        layout.addWidget(scroll, 1)
        
        # Aktif kalibrasyon durumu
        self.status_frame = QFrame()
        self.status_frame.setStyleSheet(
            "QFrame { background: #161b22; border: 1px solid #21262d; border-radius: 8px; }"
        )
        status_layout = QVBoxLayout(self.status_frame)
        
        self.status_label = QLabel("Kalibrasyon bekleniyor...")
        self.status_label.setStyleSheet("color: #8b949e; font-size: 11px;")
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 30)
        self.progress_bar.setValue(0)
        status_layout.addWidget(self.progress_bar)
        
        layout.addWidget(self.status_frame)
        
        # Alt butonlar
        btn_row = QHBoxLayout()
        
        self.demo_btn = QPushButton("🔄  Demo Verileri Yükle")
        self.demo_btn.clicked.connect(self._load_demo)
        btn_row.addWidget(self.demo_btn)
        
        btn_row.addStretch()
        
        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        
        layout.addLayout(btn_row)
    
    def _build_room_row(self, room: str) -> dict:
        widget = QFrame()
        widget.setStyleSheet(
            "QFrame { background: #161b22; border: 1px solid #21262d; "
            "border-radius: 8px; } "
            "QFrame:hover { border-color: #30363d; }"
        )
        
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(12, 10, 12, 10)
        
        # İkon ve isim
        icon_lbl = QLabel(ROOM_ICONS.get(room, "🏠"))
        icon_lbl.setFont(QFont("Segoe UI Emoji", 18))
        icon_lbl.setFixedWidth(30)
        layout.addWidget(icon_lbl)
        
        name_lbl = QLabel(room)
        name_lbl.setFont(QFont("Segoe UI", 11))
        name_lbl.setFixedWidth(120)
        layout.addWidget(name_lbl)
        
        # Durum
        status_lbl = QLabel("Kalibre edilmedi")
        status_lbl.setStyleSheet("color: #484f58; font-size: 10px;")
        status_lbl.setFixedWidth(120)
        layout.addWidget(status_lbl)
        
        layout.addStretch()
        
        # Buton
        cal_btn = QPushButton("Kalibre Et")
        cal_btn.setFixedWidth(100)
        cal_btn.setStyleSheet(
            f"QPushButton {{ "
            f"background: {ROOM_COLORS.get(room, '#30363d')}22; "
            f"color: {ROOM_COLORS.get(room, '#c9d1d9')}; "
            f"border: 1px solid {ROOM_COLORS.get(room, '#30363d')}66; "
            f"border-radius: 6px; padding: 6px 12px; }}"
            f"QPushButton:hover {{ background: {ROOM_COLORS.get(room, '#30363d')}44; }}"
        )
        cal_btn.clicked.connect(lambda _, r=room: self._start_calibration(r))
        layout.addWidget(cal_btn)
        
        return {
            "widget": widget,
            "status": status_lbl,
            "button": cal_btn,
        }
    
    def _start_calibration(self, room: str):
        if self._calibrating:
            return
        
        self._calibrating = True
        self._current_room = room
        
        # Butonu devre dışı bırak
        for r, row in self._room_rows.items():
            row["button"].setEnabled(False)
        
        self.status_label.setText(f"⚙ {room} kalibre ediliyor — lütfen bekleyin...")
        self.status_label.setStyleSheet(f"color: {ROOM_COLORS.get(room, '#c9d1d9')}; font-size: 11px;")
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background: {ROOM_COLORS.get(room, '#3fb950')}; border-radius: 3px; }}"
        )
        
        self.engine.start_room_calibration(room)
        self._prog_timer.start(100)
    
    def _check_progress(self):
        if not self.engine.classifier.is_calibrating:
            self._prog_timer.stop()
            self._on_calibration_done()
            return
        
        count, total = self.engine.classifier.calibration_progress
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(count)
    
    def _on_calibration_done(self):
        self._calibrating = False
        room = self._current_room
        
        self.status_label.setText(f"✓ {room} kalibrasyonu tamamlandı!")
        self.status_label.setStyleSheet("color: #3fb950; font-size: 11px;")
        self.progress_bar.setValue(self.progress_bar.maximum())
        
        # Butonu güncelle
        if room in self._room_rows:
            row = self._room_rows[room]
            row["status"].setText("✓ Kalibre edildi")
            row["status"].setStyleSheet(
                f"color: {ROOM_COLORS.get(room, '#3fb950')}; font-size: 10px;"
            )
        
        # Tüm butonları yeniden etkinleştir
        for r, row in self._room_rows.items():
            row["button"].setEnabled(True)
        
        self._refresh_status()
    
    def _refresh_status(self):
        calibrated = self.engine.calibrated_rooms
        for room, row in self._room_rows.items():
            if room in calibrated:
                row["status"].setText("✓ Kalibre edildi")
                row["status"].setStyleSheet(
                    f"color: {ROOM_COLORS.get(room, '#3fb950')}; font-size: 10px;"
                )
    
    def _load_demo(self):
        self.engine.classifier.load_demo_fingerprints()
        self._refresh_status()
        self.status_label.setText("✓ Demo verileri yüklendi — tüm odalar hazır!")
        self.status_label.setStyleSheet("color: #3fb950; font-size: 11px;")
    
    def closeEvent(self, event):
        if self._calibrating:
            self.engine.cancel_calibration()
        self._prog_timer.stop()
        super().closeEvent(event)
