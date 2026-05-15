"""
Sistem Tepsisi İkonu
Arka planda çalışırken bildirimler gönderir
"""

from PyQt6.QtWidgets import (
    QSystemTrayIcon, QMenu, QApplication
)
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QBrush, QPen, QFont
from PyQt6.QtCore import Qt, QTimer, QSize


def _build_tray_icon(color: str = "#58a6ff") -> QIcon:
    """
    Programatik olarak 32x32 bir Wi-Fi ikonu oluştur.
    Harici dosya gerektirmez.
    """
    size = 32
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)

    painter = QPainter(px)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    c = QColor(color)

    # Wi-Fi dalgaları (3 yay)
    pen = QPen(c, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    cx, cy = size // 2, size - 6

    for i, (r, alpha) in enumerate([(14, 255), (9, 190), (4, 130)]):
        c2 = QColor(color)
        c2.setAlpha(alpha)
        pen2 = QPen(c2, 2.5 - i * 0.4)
        pen2.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen2)
        painter.drawArc(cx - r, cy - r, r * 2, r * 2, 30 * 16, 120 * 16)

    # Merkez nokta
    painter.setBrush(QBrush(c))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(cx - 2, cy - 2, 4, 4)

    painter.end()
    return QIcon(px)


class TrayManager:
    """Sistem tepsisi ikonu ve bildirim yöneticisi."""

    # Ardışık bildirimler arasındaki minimum süre (ms)
    NOTIFICATION_COOLDOWN_MS = 5000

    def __init__(self, main_window):
        self._window = main_window
        self._tray: QSystemTrayIcon | None = None
        self._last_notification_time = 0
        self._motion_notification_sent = False
        self._setup()

    def _setup(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self._tray = QSystemTrayIcon(self._window)
        self._tray.setIcon(_build_tray_icon("#58a6ff"))
        self._tray.setToolTip("Wi-Fi Motion Detector — Çalışıyor")

        menu = QMenu()
        show_action = menu.addAction("Pencereyi Göster")
        show_action.triggered.connect(self._show_window)
        menu.addSeparator()
        quit_action = menu.addAction("Çıkış")
        quit_action.triggered.connect(QApplication.quit)

        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_tray_activated)
        self._tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._show_window()

    def _show_window(self):
        self._window.showNormal()
        self._window.activateWindow()
        self._window.raise_()

    def notify_motion(self, room: str, probability: float):
        """Hareket algılandığında bildirim gönder."""
        if self._tray is None:
            return

        import time
        now = int(time.time() * 1000)
        if now - self._last_notification_time < self.NOTIFICATION_COOLDOWN_MS:
            return

        self._last_notification_time = now
        pct = int(probability * 100)
        self._tray.showMessage(
            "⚡ Hareket Algılandı",
            f"{room} odasında hareket tespit edildi (%{pct} olasılık)",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )
        # İkon kırmızıya dön
        self._tray.setIcon(_build_tray_icon("#f78166"))
        QTimer.singleShot(3000, self._reset_icon)

    def notify_idle(self):
        """Sessizlik bildirimi (isteğe bağlı)."""
        if self._tray is None:
            return
        self._reset_icon()

    def _reset_icon(self):
        if self._tray:
            self._tray.setIcon(_build_tray_icon("#58a6ff"))

    def update_tooltip(self, room: str, rssi: float, motion: bool):
        if self._tray is None:
            return
        motion_txt = " | ⚡ Hareket" if motion else ""
        self._tray.setToolTip(
            f"Wi-Fi Motion Detector\n"
            f"Konum: {room}{motion_txt}\n"
            f"RSSI: {rssi:.1f} dBm"
        )

    def hide(self):
        if self._tray:
            self._tray.hide()
