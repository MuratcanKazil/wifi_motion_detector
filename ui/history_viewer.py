"""
Geçmiş Görüntüleyici Diyalogu
RSSI geçmişini ve oda zaman çizelgesini gösterir
"""

import numpy as np
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTabWidget, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import matplotlib
matplotlib.use("QtAgg")
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.gridspec as gridspec
import matplotlib.ticker as ticker

from core.fingerprint import ROOMS, ROOM_COLORS

_FIG_STYLE = {
    "facecolor": "#0d1117",
    "axes.facecolor": "#0d1117",
    "axes.edgecolor": "#21262d",
    "axes.labelcolor": "#8b949e",
    "xtick.color": "#8b949e",
    "ytick.color": "#8b949e",
    "text.color": "#c9d1d9",
    "grid.color": "#21262d",
    "grid.linewidth": 0.5,
}


class HistoryViewerDialog(QDialog):

    def __init__(self, last_data: dict, parent=None):
        super().__init__(parent)
        self._data = last_data
        self.setWindowTitle("Geçmiş Görüntüleyici")
        self.setModal(False)
        self.resize(820, 580)
        self.setStyleSheet("""
            QDialog { background: #0d1117; color: #c9d1d9; }
            QTabWidget::pane { border: 1px solid #21262d; background: #0d1117; border-radius: 6px; }
            QTabBar::tab {
                background: #161b22; color: #8b949e;
                border: 1px solid #21262d; border-bottom: none;
                padding: 7px 18px; font-size: 11px; border-radius: 6px 6px 0 0;
            }
            QTabBar::tab:selected { background: #0d1117; color: #c9d1d9; }
            QPushButton {
                background: #21262d; color: #c9d1d9;
                border: 1px solid #30363d; border-radius: 6px;
                padding: 7px 14px; font-size: 12px;
            }
            QPushButton:hover { background: #30363d; }
        """)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = QLabel("📈  RSSI Geçmişi & Analiz")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #f0f6fc;")
        layout.addWidget(title)

        tabs = QTabWidget()

        # Tab 1: RSSI Geçmişi
        tab1 = QWidget()
        t1_layout = QVBoxLayout(tab1)
        t1_layout.setContentsMargins(4, 4, 4, 4)
        self._canvas_rssi = self._make_rssi_canvas()
        t1_layout.addWidget(self._canvas_rssi)
        tabs.addTab(tab1, "RSSI Geçmişi")

        # Tab 2: Fingerprint Profilleri
        tab2 = QWidget()
        t2_layout = QVBoxLayout(tab2)
        t2_layout.setContentsMargins(4, 4, 4, 4)
        self._canvas_fp = self._make_fingerprint_canvas()
        t2_layout.addWidget(self._canvas_fp)
        tabs.addTab(tab2, "Oda Profilleri")

        # Tab 3: Varyans Dağılımı
        tab3 = QWidget()
        t3_layout = QVBoxLayout(tab3)
        t3_layout.setContentsMargins(4, 4, 4, 4)
        self._canvas_dist = self._make_distribution_canvas()
        t3_layout.addWidget(self._canvas_dist)
        tabs.addTab(tab3, "Dağılım Analizi")

        layout.addWidget(tabs, 1)

        # Alt butonlar
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("Kapat")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _base_fig(self) -> Figure:
        with matplotlib.rc_context(_FIG_STYLE):
            fig = Figure(facecolor="#0d1117", tight_layout=False)
        return fig

    def _make_rssi_canvas(self) -> FigureCanvas:
        fig = self._base_fig()
        gs = gridspec.GridSpec(3, 1, figure=fig,
                               hspace=0.5, top=0.93, bottom=0.08,
                               left=0.08, right=0.97)

        raw = self._data.get("raw_history", [])
        ema = self._data.get("ema_history", [])
        var = self._data.get("variance_history", [])
        t   = self._data.get("time_history", [])

        for ax in [fig.add_subplot(gs[i]) for i in range(3)]:
            ax.set_facecolor("#0d1117")
            for sp in ax.spines.values():
                sp.set_color("#21262d")
            ax.tick_params(colors="#8b949e", labelsize=8)
            ax.grid(True, color="#21262d", linewidth=0.4)
            ax.set_axisbelow(True)

        axes = [fig.axes[i] for i in range(3)]

        if t and raw:
            axes[0].plot(t, raw, color="#58a6ff", linewidth=0.8, alpha=0.7)
            axes[0].plot(t, ema, color="#3fb950", linewidth=1.5)
            axes[0].set_title("Ham RSSI & EMA", color="#c9d1d9", fontsize=9, pad=4)
            axes[0].set_ylabel("dBm", color="#8b949e", fontsize=8)
            axes[0].fill_between(t, ema, min(ema) - 5, color="#3fb950", alpha=0.06)

        if t and var:
            axes[1].plot(t, var, color="#f78166", linewidth=1.2)
            axes[1].fill_between(t, var, 0, color="#f78166", alpha=0.15)
            axes[1].axhline(
                self._data.get("threshold", 8.0),
                color="#ffa657", linewidth=0.8, linestyle="--", alpha=0.6
            )
            axes[1].set_title("Varyans (Hareket Enerjisi)", color="#c9d1d9", fontsize=9, pad=4)
            axes[1].set_ylabel("Var", color="#8b949e", fontsize=8)

        if t:
            # Konum olasılık geçmişi (anlık olarak prob'ları çiz)
            probs = self._data.get("probabilities", {})
            colors = list(ROOM_COLORS.values())
            for i, room in enumerate(ROOMS):
                prob = probs.get(room, 0.25)
                axes[2].barh(room, prob, color=colors[i % len(colors)] + "cc", height=0.5)
            axes[2].set_xlim(0, 1)
            axes[2].set_title("Anlık Konum Olasılıkları", color="#c9d1d9", fontsize=9, pad=4)
            axes[2].set_xlabel("Olasılık", color="#8b949e", fontsize=8)
            axes[2].tick_params(axis="y", labelsize=8, colors="#c9d1d9")

        fig.text(0.5, 0.01, "Zaman (saniye)", ha="center", color="#8b949e", fontsize=8)

        canvas = FigureCanvas(fig)
        canvas.setStyleSheet("background: #0d1117;")
        return canvas

    def _make_fingerprint_canvas(self) -> FigureCanvas:
        """Her oda için RSSI dağılım kutu grafiği."""
        fig = self._base_fig()
        ax = fig.add_subplot(111)
        ax.set_facecolor("#0d1117")
        for sp in ax.spines.values():
            sp.set_color("#21262d")
        ax.tick_params(colors="#8b949e", labelsize=9)
        ax.grid(True, color="#21262d", linewidth=0.4, axis="y")
        ax.set_axisbelow(True)
        fig.subplots_adjust(top=0.92, bottom=0.12, left=0.1, right=0.97)

        fp_data = self._data.get("fingerprint_data", {})
        if fp_data:
            positions = range(len(fp_data))
            room_names = list(fp_data.keys())
            box_data  = [fp_data[r] for r in room_names]
            colors    = [ROOM_COLORS.get(r, "#58a6ff") for r in room_names]

            bp = ax.boxplot(
                box_data,
                positions=list(positions),
                widths=0.5,
                patch_artist=True,
                showfliers=False,
            )
            for patch, color in zip(bp["boxes"], colors):
                patch.set_facecolor(color + "44")
                patch.set_edgecolor(color)
            for el in bp["medians"]:
                el.set_color("#f0f6fc")
                el.set_linewidth(2)
            for el in bp["whiskers"] + bp["caps"]:
                el.set_color("#8b949e")

            ax.set_xticks(list(positions))
            ax.set_xticklabels(room_names, color="#c9d1d9", fontsize=9)
        else:
            ax.text(0.5, 0.5, "Kalibrasyon verisi yok.\nKalibrasyon yaparak oda profilleri oluşturun.",
                    transform=ax.transAxes, color="#8b949e",
                    ha="center", va="center", fontsize=10)

        ax.set_title("Oda RSSI Profilleri (Box-Whisker)", color="#c9d1d9", fontsize=10, pad=8)
        ax.set_ylabel("RSSI (dBm)", color="#8b949e", fontsize=9)

        canvas = FigureCanvas(fig)
        canvas.setStyleSheet("background: #0d1117;")
        return canvas

    def _make_distribution_canvas(self) -> FigureCanvas:
        """RSSI ve Varyans histogramları."""
        fig = self._base_fig()
        gs = gridspec.GridSpec(1, 2, figure=fig,
                               wspace=0.35, top=0.90, bottom=0.12,
                               left=0.09, right=0.97)

        raw = self._data.get("raw_history", [])
        var = self._data.get("variance_history", [])

        for idx, (data, color, title, xlabel) in enumerate([
            (raw, "#58a6ff", "RSSI Dağılımı", "dBm"),
            (var, "#f78166", "Varyans Dağılımı", "Varyans"),
        ]):
            ax = fig.add_subplot(gs[idx])
            ax.set_facecolor("#0d1117")
            for sp in ax.spines.values():
                sp.set_color("#21262d")
            ax.tick_params(colors="#8b949e", labelsize=8)
            ax.grid(True, color="#21262d", linewidth=0.4)
            ax.set_axisbelow(True)

            if data:
                ax.hist(data, bins=30, color=color, alpha=0.7, edgecolor="#0d1117")
                mean_val = np.mean(data)
                ax.axvline(mean_val, color="#f0f6fc", linewidth=1.2, linestyle="--", alpha=0.7)
                ax.text(mean_val, ax.get_ylim()[1] * 0.9,
                        f" μ={mean_val:.1f}", color="#f0f6fc", fontsize=8)

            ax.set_title(title, color="#c9d1d9", fontsize=9, pad=6)
            ax.set_xlabel(xlabel, color="#8b949e", fontsize=8)
            ax.set_ylabel("Frekans", color="#8b949e", fontsize=8)

        canvas = FigureCanvas(fig)
        canvas.setStyleSheet("background: #0d1117;")
        return canvas
