#!/usr/bin/env python3
"""
Wi-Fi RSSI Tabanlı Hareket Algılama ve Konum Tahminleme Sistemi
Ana uygulama giriş noktası
"""

import sys
import os

# Uygulama kök dizinini path'e ekle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    # PyQt6 6.x'te yüksek DPI varsayılan olarak açık, eski attribute kaldırıldı
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

    app = QApplication(sys.argv)
    app.setApplicationName("Wi-Fi Motion Detector")
    app.setOrganizationName("RSSI Analytics")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
