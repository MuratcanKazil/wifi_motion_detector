"""
Oda Isı Haritası Paneli
Evin kat planını ve anlık aktiviteyi gösterir
"""

import math
import time
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout
)
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF, pyqtSlot
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QLinearGradient,
    QRadialGradient, QPainterPath, QFontMetrics
)

from core.fingerprint import ROOMS, ROOM_COLORS, ROOM_ICONS


class RoomWidget(QWidget):
    """Tek bir oda kutucuğu."""
    
    def __init__(self, room_name: str, parent=None):
        super().__init__(parent)
        self.room_name = room_name
        self.probability = 0.25
        self.is_active = False
        self.is_calibrated = False
        self.motion_pulse = 0.0
        self._anim_phase = 0.0
        self.color = QColor(ROOM_COLORS.get(room_name, "#4a9eff"))
        self.setMinimumSize(100, 70)
        
        # Animasyon timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(50)
    
    def _animate(self):
        if self.is_active:
            self._anim_phase += 0.1
            if self._anim_phase > math.pi * 2:
                self._anim_phase = 0
        self.update()
    
    def set_probability(self, prob: float, motion: bool):
        self.probability = prob
        self.is_active = prob > 0.35
        self.motion_pulse = 1.0 if motion and self.is_active else 0.0
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w, h = self.width(), self.height()
        rect = QRectF(3, 3, w - 6, h - 6)
        
        # Arka plan gradyanı
        base_alpha = int(30 + self.probability * 120)
        
        if self.is_active:
            pulse = 0.5 + 0.5 * math.sin(self._anim_phase)
            glow_alpha = int(base_alpha + pulse * 40)
            
            grad = QRadialGradient(w / 2, h / 2, max(w, h) / 1.5)
            c1 = QColor(self.color)
            c1.setAlpha(glow_alpha)
            c2 = QColor(self.color)
            c2.setAlpha(int(glow_alpha * 0.3))
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            painter.setBrush(QBrush(grad))
        else:
            bg = QColor(22, 27, 34)
            bg_active = QColor(self.color)
            bg_active.setAlpha(base_alpha)
            
            grad = QLinearGradient(0, 0, 0, h)
            grad.setColorAt(0, bg_active)
            grad.setColorAt(1, bg)
            painter.setBrush(QBrush(grad))
        
        # Kenarlık
        border_color = QColor(self.color)
        border_alpha = int(80 + self.probability * 175)
        if self.is_active:
            border_alpha = min(255, border_alpha + 60)
        border_color.setAlpha(border_alpha)
        
        pen = QPen(border_color, 1.5 if self.is_active else 1.0)
        painter.setPen(pen)
        
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.drawPath(path)
        
        # İkon
        icon = ROOM_ICONS.get(self.room_name, "🏠")
        painter.setPen(QPen(QColor(200, 200, 200, 200)))
        icon_font = QFont("Segoe UI Emoji", 18)
        painter.setFont(icon_font)
        icon_rect = QRectF(0, 4, w, h * 0.55)
        painter.drawText(icon_rect, Qt.AlignmentFlag.AlignHCenter, icon)
        
        # Oda adı
        name_color = QColor(201, 209, 217)
        if self.is_active:
            name_color = QColor(255, 255, 255)
        painter.setPen(QPen(name_color))
        
        name_font = QFont("Segoe UI", 8, QFont.Weight.Bold if self.is_active else QFont.Weight.Normal)
        painter.setFont(name_font)
        name_rect = QRectF(2, h * 0.55, w - 4, h * 0.25)
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignCenter, self.room_name)
        
        # Yüzde
        pct_text = f"%{int(self.probability * 100)}"
        pct_color = QColor(self.color) if self.is_active else QColor(139, 148, 158)
        pct_color.setAlpha(220)
        painter.setPen(QPen(pct_color))
        
        pct_font = QFont("Consolas", 9, QFont.Weight.Bold)
        painter.setFont(pct_font)
        pct_rect = QRectF(2, h * 0.78, w - 4, h * 0.2)
        painter.drawText(pct_rect, Qt.AlignmentFlag.AlignCenter, pct_text)
        
        # Kalibrasyon göstergesi
        if self.is_calibrated:
            cal_color = QColor("#3fb950")
            cal_color.setAlpha(180)
            painter.setBrush(QBrush(cal_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QRectF(w - 12, 6, 8, 8))
        
        painter.end()


class RoomPanel(QWidget):
    """Tüm odaları gösteren ızgara panel."""
    
    def __init__(self):
        super().__init__()
        self._setup_ui()
        self._room_widgets = {}
        self._build_rooms()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QFrame()
        header.setObjectName("panelHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 8, 14, 8)
        
        title = QLabel("🏠  Kat Planı — Oda Aktivitesi")
        title.setObjectName("panelTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        self.active_label = QLabel("")
        self.active_label.setStyleSheet("color: #3fb950; font-size: 11px; font-weight: bold;")
        header_layout.addWidget(self.active_label)
        
        layout.addWidget(header)
        
        # Oda grid
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setContentsMargins(10, 8, 10, 8)
        self.grid_layout.setSpacing(8)
        layout.addWidget(self.grid_widget, 1)
    
    def _build_rooms(self):
        positions = {
            "Mutfak": (0, 0),
            "Oturma Odası": (0, 1),
            "Yatak Odası": (1, 0),
            "Koridor": (1, 1),
        }
        
        for room in ROOMS:
            widget = RoomWidget(room)
            row, col = positions.get(room, (0, 0))
            self.grid_layout.addWidget(widget, row, col)
            self._room_widgets[room] = widget
        
        # Eşit dağılım
        for i in range(2):
            self.grid_layout.setRowStretch(i, 1)
            self.grid_layout.setColumnStretch(i, 1)
    
    def update_data(self, data: dict):
        probabilities = data.get("probabilities", {})
        motion = data.get("motion", False)
        best_room = data.get("best_room", "")
        calibrated = data.get("calibrated_rooms", [])
        
        for room, widget in self._room_widgets.items():
            prob = probabilities.get(room, 0.25)
            widget.set_probability(prob, motion)
            widget.is_calibrated = room in calibrated
        
        if best_room:
            pct = int(probabilities.get(best_room, 0) * 100)
            self.active_label.setText(f"En Olası: {best_room} (%{pct})")
