"""
Grafik Paneli
Gerçek zamanlı RSSI ve Varyans grafikleri
"""

import numpy as np
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
import matplotlib.gridspec as gridspec


# Renk paleti
COLORS = {
    "bg": "#0d1117",
    "panel": "#161b22",
    "border": "#21262d",
    "text": "#c9d1d9",
    "muted": "#8b949e",
    "raw": "#58a6ff",
    "ema": "#3fb950",
    "variance": "#f78166",
    "motion": "#ffa657",
    "grid": "#21262d",
    "fill_raw": "rgba(88,166,255,0.1)",
}


class ChartPanel(QWidget):
    
    def __init__(self):
        super().__init__()
        self._setup_ui()
        self._first_update = True
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Panel başlığı
        header = QFrame()
        header.setObjectName("panelHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 8, 14, 8)
        
        title = QLabel("📊  Gerçek Zamanlı Sinyal Analizi")
        title.setObjectName("panelTitle")
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Lejand
        for color, label in [("#58a6ff", "Ham RSSI"), 
                               ("#3fb950", "EMA (Filtrelenmiş)"),
                               ("#f78166", "Hareket Enerjisi")]:
            dot = QLabel(f"● {label}")
            dot.setStyleSheet(f"color: {color}; font-size: 11px;")
            header_layout.addWidget(dot)
        
        layout.addWidget(header)
        
        # Matplotlib canvas
        self.figure = Figure(facecolor="#0d1117")
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setStyleSheet("background: #0d1117;")
        layout.addWidget(self.canvas, 1)
        
        self._setup_axes()
    
    def _setup_axes(self):
        self.figure.clear()
        
        gs = gridspec.GridSpec(
            2, 1,
            figure=self.figure,
            hspace=0.35,
            top=0.92, bottom=0.10,
            left=0.07, right=0.97
        )
        
        # Üst: RSSI grafiği
        self.ax_rssi = self.figure.add_subplot(gs[0])
        self._style_axis(self.ax_rssi, "RSSI (dBm)", y_label="dBm")
        self.ax_rssi.set_ylim(-100, -30)
        
        # Alt: Varyans / Motion Energy
        self.ax_var = self.figure.add_subplot(gs[1])
        self._style_axis(self.ax_var, "Hareket Enerjisi (Varyans)", y_label="Varyans")
        self.ax_var.set_ylim(0, 60)
        
        # Çizgi nesneleri
        self.line_raw, = self.ax_rssi.plot(
            [], [], color="#58a6ff", linewidth=1.0, alpha=0.6,
            label="Ham RSSI", zorder=2
        )
        self.line_ema, = self.ax_rssi.plot(
            [], [], color="#3fb950", linewidth=2.0,
            label="EMA", zorder=3
        )
        self.fill_raw = None
        
        self.line_var, = self.ax_var.plot(
            [], [], color="#f78166", linewidth=1.5,
            label="Varyans", zorder=2
        )
        self.fill_var = None
        
        # Eşik çizgisi
        self.threshold_line = self.ax_var.axhline(
            y=8.0, color="#ffa657", linewidth=1.0,
            linestyle="--", alpha=0.7, label="Eşik"
        )
        self.threshold_text = self.ax_var.text(
            0.98, 8.5, "Eşik", transform=self.ax_var.get_yaxis_transform(),
            color="#ffa657", fontsize=8, ha="right", alpha=0.8
        )
        
        # Motion overlay
        self.motion_spans = []
    
    def _style_axis(self, ax, title: str, y_label: str = ""):
        ax.set_facecolor("#0d1117")
        ax.tick_params(colors="#8b949e", labelsize=9)
        ax.set_xlabel("Zaman (s)", color="#8b949e", fontsize=9)
        ax.set_ylabel(y_label, color="#8b949e", fontsize=9)
        ax.set_title(title, color="#c9d1d9", fontsize=10, 
                     fontweight="bold", pad=6)
        
        for spine in ax.spines.values():
            spine.set_color("#21262d")
            spine.set_linewidth(0.8)
        
        ax.xaxis.set_tick_params(colors="#8b949e")
        ax.yaxis.set_tick_params(colors="#8b949e")
        ax.grid(True, color="#21262d", linewidth=0.5, alpha=0.8)
        ax.set_axisbelow(True)
    
    def update_data(self, data: dict):
        raw_history = data.get("raw_history", [])
        ema_history = data.get("ema_history", [])
        var_history = data.get("variance_history", [])
        time_history = data.get("time_history", [])
        motion = data.get("motion", False)
        
        if not time_history:
            return
        
        t = np.array(time_history)
        
        # RSSI güncelle
        if len(raw_history) == len(t):
            self.line_raw.set_data(t, raw_history)
        if len(ema_history) == len(t):
            self.line_ema.set_data(t, ema_history)
        
        # Varyans güncelle
        if len(var_history) == len(t):
            self.line_var.set_data(t, var_history)
        
        # X ekseni sınırlarını güncelle
        if len(t) > 1:
            t_min = max(0, t[-1] - 30)
            t_max = t[-1] + 0.5
            self.ax_rssi.set_xlim(t_min, t_max)
            self.ax_var.set_xlim(t_min, t_max)
            
            # Y eksenini otomatik ayarla
            visible_raw = [
                v for v, tt in zip(raw_history, time_history) 
                if tt >= t_min
            ]
            if visible_raw:
                y_min = min(visible_raw) - 8
                y_max = max(visible_raw) + 8
                self.ax_rssi.set_ylim(y_min, y_max)
            
            visible_var = [
                v for v, tt in zip(var_history, time_history)
                if tt >= t_min
            ]
            if visible_var:
                y_max = max(max(visible_var) * 1.3, 15)
                self.ax_var.set_ylim(0, y_max)
        
        # Hareket eşiği güncellenmişse
        # (eşik değeri engine'den alınmalı ama basitlik için sabit)
        
        # Doldurma alanlarını yenile
        self._update_fills(t, raw_history, ema_history, var_history)
        
        # Motion vurgulama
        self._update_motion_highlight(t, var_history, motion)
        
        self.canvas.draw_idle()
    
    def _update_fills(self, t, raw, ema, var):
        """Alan doldurmaları güncelle."""
        # Eski fill'leri kaldır
        for coll in self.ax_rssi.collections:
            coll.remove()
        for coll in self.ax_var.collections:
            coll.remove()
        
        if len(t) > 1 and len(ema) > 1 and len(t) == len(ema):
            # EMA altı dolgu
            self.ax_rssi.fill_between(
                t, ema, min(ema) - 5,
                color="#3fb950", alpha=0.06
            )
        
        if len(t) > 1 and len(var) > 1 and len(t) == len(var):
            # Varyans altı dolgu
            self.ax_var.fill_between(
                t, var, 0,
                color="#f78166", alpha=0.15
            )
    
    def _update_motion_highlight(self, t, var, motion_active: bool):
        """Hareket aktifken arka planı vurgula."""
        if motion_active and len(t) > 0:
            self.ax_rssi.set_facecolor("#1a1008")
            self.ax_var.set_facecolor("#1a1008")
        else:
            self.ax_rssi.set_facecolor("#0d1117")
            self.ax_var.set_facecolor("#0d1117")
    
    def update_threshold(self, value: float):
        """Eşik çizgisini güncelle."""
        self.threshold_line.set_ydata([value, value])
        self.canvas.draw_idle()
