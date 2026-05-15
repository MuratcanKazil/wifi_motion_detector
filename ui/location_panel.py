"""
Konum Olasılık Paneli
En olası konumu ve yüzdelerini gösteren sağ panel
"""

import math
import time
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QProgressBar, QSlider, QSpacerItem, QSizePolicy, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QLinearGradient,
    QFont, QPainterPath
)

from core.fingerprint import ROOMS, ROOM_COLORS, ROOM_ICONS


class ProbBar(QWidget):
    """Animasyonlu olasılık bar çubuğu."""
    
    def __init__(self, room_name: str, parent=None):
        super().__init__(parent)
        self.room_name = room_name
        self.probability = 0.25
        self._display_prob = 0.25  # Animasyonlu değer
        self.color = QColor(ROOM_COLORS.get(room_name, "#4a9eff"))
        self.setFixedHeight(52)
        
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(30)
    
    def _animate(self):
        diff = self.probability - self._display_prob
        self._display_prob += diff * 0.15
        self.update()
    
    def set_probability(self, prob: float):
        self.probability = prob
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w, h = self.width(), self.height()
        icon = ROOM_ICONS.get(self.room_name, "🏠")
        prob = self._display_prob
        
        # Arka plan
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(22, 27, 34)))
        painter.drawRoundedRect(0, 0, w, h, 6, 6)
        
        # İkon
        painter.setPen(QPen(QColor(200, 200, 200, 180)))
        painter.setFont(QFont("Segoe UI Emoji", 14))
        painter.drawText(QRectF(6, 0, 30, h), Qt.AlignmentFlag.AlignVCenter, icon)
        
        # Oda adı
        painter.setPen(QPen(QColor(201, 209, 217)))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(QRectF(40, 2, 100, 20), Qt.AlignmentFlag.AlignVCenter, self.room_name)
        
        # Yüzde metni
        pct_text = f"%{int(prob * 100)}"
        pct_color = QColor(self.color)
        if prob > 0.4:
            pct_color = QColor(255, 255, 255)
        painter.setPen(QPen(pct_color))
        painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        painter.drawText(QRectF(w - 50, 2, 44, 20), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, pct_text)
        
        # Bar alanı
        bar_x, bar_y = 40, 26
        bar_w = w - 50
        bar_h = 12
        
        # Bar arka planı
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(33, 38, 45)))
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 4, 4)
        
        # Dolu kısım
        fill_w = int(bar_w * min(1.0, max(0.0, prob)))
        if fill_w > 0:
            grad = QLinearGradient(bar_x, 0, bar_x + bar_w, 0)
            c_start = QColor(self.color)
            c_start.setAlpha(200)
            c_end = QColor(self.color)
            c_end.setAlpha(255)
            grad.setColorAt(0, c_start)
            grad.setColorAt(1, c_end)
            painter.setBrush(QBrush(grad))
            painter.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 4, 4)
            
            # Parlama efekti
            shine = QLinearGradient(bar_x, bar_y, bar_x, bar_y + bar_h)
            shine.setColorAt(0, QColor(255, 255, 255, 50))
            shine.setColorAt(0.5, QColor(255, 255, 255, 0))
            painter.setBrush(QBrush(shine))
            painter.drawRoundedRect(bar_x, bar_y, fill_w, bar_h // 2, 4, 4)
        
        painter.end()


class LocationPanel(QWidget):
    """Konum olasılıkları ve sistem durumu paneli."""
    
    def __init__(self):
        super().__init__()
        self.setObjectName("locationPanel")
        self.setMinimumWidth(260)
        self.setMaximumWidth(320)
        self._setup_ui()
        self._prob_bars = {}
        self._build_bars()
        self._motion_phase = 0.0
        self._motion_active = False
        
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animate_motion)
        self._anim_timer.start(50)
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Header
        header = QFrame()
        header.setObjectName("panelHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 8, 14, 8)
        title = QLabel("📍  Konum Tahmini")
        title.setObjectName("panelTitle")
        header_layout.addWidget(title)
        layout.addWidget(header)
        
        # Ana içerik
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)
        content_layout.setSpacing(10)
        
        # Büyük konum göstergesi
        self.main_location = LocationDisplay()
        content_layout.addWidget(self.main_location)
        
        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #21262d;")
        content_layout.addWidget(sep)
        
        # Bar chartlar başlığı
        bars_title = QLabel("Tüm Odalar")
        bars_title.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
        content_layout.addWidget(bars_title)
        
        self.bars_container = QWidget()
        self.bars_layout = QVBoxLayout(self.bars_container)
        self.bars_layout.setContentsMargins(0, 0, 0, 0)
        self.bars_layout.setSpacing(5)
        content_layout.addWidget(self.bars_container)
        
        # Separator
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color: #21262d;")
        content_layout.addWidget(sep2)
        
        # Hareket göstergesi
        motion_title = QLabel("Hareket Durumu")
        motion_title.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
        content_layout.addWidget(motion_title)
        
        self.motion_widget = MotionIndicator()
        self.motion_widget.setFixedHeight(70)
        content_layout.addWidget(self.motion_widget)
        
        # Separator
        sep3 = QFrame()
        sep3.setFrameShape(QFrame.Shape.HLine)
        sep3.setStyleSheet("color: #21262d;")
        content_layout.addWidget(sep3)
        
        # RSSI İstatistikleri
        stats_title = QLabel("Sinyal İstatistikleri")
        stats_title.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
        content_layout.addWidget(stats_title)
        
        self.stats_widget = StatsWidget()
        content_layout.addWidget(self.stats_widget)
        
        content_layout.addStretch()
        
        # Ayarlar
        sep4 = QFrame()
        sep4.setFrameShape(QFrame.Shape.HLine)
        sep4.setStyleSheet("color: #21262d;")
        content_layout.addWidget(sep4)
        
        settings_title = QLabel("Parametre Ayarları")
        settings_title.setStyleSheet("color: #8b949e; font-size: 10px; font-weight: bold;")
        content_layout.addWidget(settings_title)
        
        self.settings_widget = SettingsWidget()
        content_layout.addWidget(self.settings_widget)
        
        layout.addWidget(content, 1)
    
    def _build_bars(self):
        for room in ROOMS:
            bar = ProbBar(room)
            self.bars_layout.addWidget(bar)
            self._prob_bars[room] = bar
    
    def update_data(self, data: dict):
        probabilities = data.get("probabilities", {})
        best_room = data.get("best_room", "")
        best_prob = data.get("best_prob", 0.0)
        motion = data.get("motion", False)
        motion_energy = data.get("motion_energy", 0.0)
        stats = data.get("stats", {})
        
        # Barları güncelle
        for room, bar in self._prob_bars.items():
            bar.set_probability(probabilities.get(room, 0.25))
        
        # Ana konum
        self.main_location.set_data(best_room, best_prob)
        
        # Hareket göstergesi
        self.motion_widget.set_data(motion, motion_energy)
        self._motion_active = motion
        
        # İstatistikler
        self.stats_widget.update(
            data.get("raw", 0),
            data.get("ema", 0),
            data.get("variance", 0),
            stats,
            motion_events=data.get("motion_events", 0),
            sim_room=data.get("sim_room", ""),
        )
    
    def _animate_motion(self):
        if self._motion_active:
            self._motion_phase += 0.1


class LocationDisplay(QWidget):
    """Büyük konum göstergesi."""
    
    def __init__(self):
        super().__init__()
        self.room = "Belirleniyor..."
        self.probability = 0.0
        self.setFixedHeight(85)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)
    
    def _tick(self):
        self._phase += 0.05
        self.repaint()
    
    def set_data(self, room: str, prob: float):
        self.room = room
        self.probability = prob
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w, h = self.width(), self.height()
        color = QColor(ROOM_COLORS.get(self.room, "#4a9eff"))
        
        # Arka plan
        alpha = int(20 + self.probability * 60)
        bg = QColor(color)
        bg.setAlpha(alpha)
        painter.setBrush(QBrush(bg))
        
        border = QColor(color)
        border.setAlpha(int(80 + self.probability * 120))
        painter.setPen(QPen(border, 1.5))
        
        painter.drawRoundedRect(0, 0, w, h, 10, 10)
        
        # İkon
        icon = ROOM_ICONS.get(self.room, "📍")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setFont(QFont("Segoe UI Emoji", 24))
        painter.setPen(QPen(QColor(255, 255, 255, 220)))
        painter.drawText(QRectF(12, 0, 44, h), Qt.AlignmentFlag.AlignVCenter, icon)
        
        # Oda adı
        painter.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(QRectF(62, 8, w - 70, 28), Qt.AlignmentFlag.AlignVCenter, self.room)
        
        # Yüzde
        pct_text = f"%{int(self.probability * 100)} olasılık"
        painter.setFont(QFont("Segoe UI", 9))
        painter.setPen(QPen(QColor(color).lighter(130)))
        painter.drawText(QRectF(62, 36, w - 70, 20), Qt.AlignmentFlag.AlignVCenter, pct_text)
        
        # Progress arc
        arc_x, arc_y = w - 52, 8
        arc_size = 36
        
        painter.setPen(QPen(QColor(33, 38, 45), 4))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(int(arc_x), int(arc_y), arc_size, arc_size, 90 * 16, -360 * 16)
        
        sweep = int(-360 * 16 * self.probability)
        painter.setPen(QPen(color, 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(int(arc_x), int(arc_y), arc_size, arc_size, 90 * 16, sweep)
        
        painter.end()


class MotionIndicator(QWidget):
    """Hareket göstergesi."""
    
    def __init__(self):
        super().__init__()
        self.motion = False
        self.energy = 0.0
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)
    
    def _tick(self):
        if self.motion:
            self._phase += 0.15
        self.repaint()
    
    def set_data(self, motion: bool, energy: float):
        self.motion = motion
        self.energy = energy
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w, h = self.width(), self.height()
        
        # Arka plan
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(22, 27, 34)))
        painter.drawRoundedRect(0, 0, w, h, 8, 8)
        
        if self.motion:
            # Animasyonlu dalgalar
            base_color = QColor("#f78166")
            for i in range(3):
                radius = 15 + i * 12 + 8 * math.sin(self._phase - i * 0.8)
                alpha = int(180 - i * 55)
                c = QColor(base_color)
                c.setAlpha(max(0, alpha))
                painter.setPen(QPen(c, 2))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(QRectF(28 - radius, h/2 - radius, radius*2, radius*2))
            
            # Merkez nokta
            painter.setBrush(QBrush(base_color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QRectF(20, h/2 - 8, 16, 16))
            
            # Metin
            painter.setPen(QPen(QColor("#f78166")))
            painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            painter.drawText(QRectF(58, 0, w - 62, h), Qt.AlignmentFlag.AlignVCenter, "HAREKET\nALGILANDI!")
        else:
            # Statik gösterge
            painter.setBrush(QBrush(QColor("#3fb950")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QRectF(20, h/2 - 7, 14, 14))
            
            painter.setPen(QPen(QColor("#3fb950")))
            painter.setFont(QFont("Segoe UI", 10))
            painter.drawText(QRectF(46, 0, w - 50, h), Qt.AlignmentFlag.AlignVCenter, "Hareketsiz")
        
        # Enerji bar
        bar_y = h - 10
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(33, 38, 45)))
        painter.drawRoundedRect(8, bar_y, w - 16, 6, 3, 3)
        
        if self.energy > 0:
            color = QColor("#f78166") if self.motion else QColor("#3fb950")
            fill_w = int((w - 16) * min(1.0, self.energy))
            painter.setBrush(QBrush(color))
            painter.drawRoundedRect(8, bar_y, fill_w, 6, 3, 3)
        
        painter.end()


class StatsWidget(QWidget):
    """RSSI istatistikleri."""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        
        self._labels = {}
        items = [
            ("raw", "Ham RSSI", "#58a6ff"),
            ("ema", "EMA", "#3fb950"),
            ("var", "Varyans", "#f78166"),
            ("std", "Std Dev", "#d2a8ff"),
            ("events", "Hareket #", "#ffa657"),
            ("room_dbg", "Oda (sim)", "#8b949e"),
        ]
        
        for key, label, color in items:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            lbl = QLabel(label + ":")
            lbl.setStyleSheet(f"color: {color}; font-size: 10px;")
            lbl.setFixedWidth(70)
            row_layout.addWidget(lbl)
            
            val = QLabel("--")
            val.setStyleSheet("color: #c9d1d9; font-size: 10px; font-family: Consolas;")
            row_layout.addWidget(val)
            row_layout.addStretch()
            
            self._labels[key] = val
            layout.addWidget(row)
    
    def update(self, raw, ema, var, stats, motion_events=0, sim_room=""):
        self._labels["raw"].setText(f"{raw:.1f} dBm")
        self._labels["ema"].setText(f"{ema:.1f} dBm")
        self._labels["var"].setText(f"{var:.2f}")
        std = stats.get("std", 0)
        self._labels["std"].setText(f"±{std:.2f} dBm")
        self._labels["events"].setText(str(motion_events))
        self._labels["room_dbg"].setText(sim_room if sim_room else "—")


class SettingsWidget(QWidget):
    """EMA alpha ve threshold sliderları."""
    
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        self.engine_ref = None
        
        # EMA Alpha
        ema_row = QWidget()
        ema_layout = QHBoxLayout(ema_row)
        ema_layout.setContentsMargins(0, 0, 0, 0)
        ema_lbl = QLabel("EMA α:")
        ema_lbl.setStyleSheet("color: #8b949e; font-size: 10px;")
        ema_lbl.setFixedWidth(50)
        ema_layout.addWidget(ema_lbl)
        
        self.ema_slider = QSlider(Qt.Orientation.Horizontal)
        self.ema_slider.setRange(1, 50)
        self.ema_slider.setValue(15)
        self.ema_slider.setFixedHeight(16)
        self.ema_slider.valueChanged.connect(self._on_ema_change)
        ema_layout.addWidget(self.ema_slider)
        
        self.ema_val_lbl = QLabel("0.15")
        self.ema_val_lbl.setStyleSheet("color: #58a6ff; font-size: 10px; font-family: Consolas; min-width: 30px;")
        ema_layout.addWidget(self.ema_val_lbl)
        layout.addWidget(ema_row)
        
        # Threshold
        thr_row = QWidget()
        thr_layout = QHBoxLayout(thr_row)
        thr_layout.setContentsMargins(0, 0, 0, 0)
        thr_lbl = QLabel("Eşik:")
        thr_lbl.setStyleSheet("color: #8b949e; font-size: 10px;")
        thr_lbl.setFixedWidth(50)
        thr_layout.addWidget(thr_lbl)
        
        self.thr_slider = QSlider(Qt.Orientation.Horizontal)
        self.thr_slider.setRange(2, 30)
        self.thr_slider.setValue(8)
        self.thr_slider.setFixedHeight(16)
        self.thr_slider.valueChanged.connect(self._on_threshold_change)
        thr_layout.addWidget(self.thr_slider)
        
        self.thr_val_lbl = QLabel("8.0")
        self.thr_val_lbl.setStyleSheet("color: #ffa657; font-size: 10px; font-family: Consolas; min-width: 30px;")
        thr_layout.addWidget(self.thr_val_lbl)
        layout.addWidget(thr_row)
    
    def _on_ema_change(self, value):
        alpha = value / 100.0
        self.ema_val_lbl.setText(f"{alpha:.2f}")
        if self.engine_ref:
            self.engine_ref.update_ema_alpha(alpha)
    
    def _on_threshold_change(self, value):
        self.thr_val_lbl.setText(f"{value:.1f}")
        if self.engine_ref:
            self.engine_ref.update_motion_threshold(float(value))
    
    def set_engine(self, engine):
        self.engine_ref = engine
