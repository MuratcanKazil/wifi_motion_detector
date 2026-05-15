"""
Ağ Tarayıcı Diyalogu
Yakındaki Wi-Fi ağlarını listeler, hedef AP seçimine izin verir
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QAbstractItemView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QBrush

from core.collector import RSSICollector


class ScanThread(QThread):
    """Arka planda ağ taraması yapar."""
    results_ready = pyqtSignal(list)

    def __init__(self, collector: RSSICollector):
        super().__init__()
        self._collector = collector

    def run(self):
        networks = self._collector.get_available_networks()
        self.results_ready.emit(networks)


class NetworkScannerDialog(QDialog):

    # Seçilen SSID dışarıya iletilir
    network_selected = pyqtSignal(str)

    STYLE = """
        QDialog { background: #0d1117; color: #c9d1d9; }
        QLabel  { color: #c9d1d9; }
        QTableWidget {
            background: #0d1117;
            color: #c9d1d9;
            border: 1px solid #21262d;
            border-radius: 6px;
            gridline-color: #21262d;
            font-size: 12px;
        }
        QTableWidget::item { padding: 6px 10px; }
        QTableWidget::item:selected {
            background: #1f6feb33;
            color: #f0f6fc;
        }
        QHeaderView::section {
            background: #161b22;
            color: #8b949e;
            border: none;
            border-bottom: 1px solid #21262d;
            padding: 6px 10px;
            font-size: 11px;
            font-weight: bold;
        }
        QPushButton {
            background: #21262d; color: #c9d1d9;
            border: 1px solid #30363d; border-radius: 6px;
            padding: 7px 14px; font-size: 12px;
        }
        QPushButton:hover { background: #30363d; }
        QPushButton#selectBtn {
            background: #1f6feb; color: #fff;
            border-color: #388bfd44;
        }
        QPushButton#selectBtn:hover { background: #388bfd; }
        QPushButton#selectBtn:disabled { background: #161b22; color: #484f58; }
    """

    def __init__(self, collector: RSSICollector, parent=None):
        super().__init__(parent)
        self._collector = collector
        self._networks: list = []
        self.setWindowTitle("Wi-Fi Ağ Tarayıcı")
        self.setModal(True)
        self.resize(500, 420)
        self.setStyleSheet(self.STYLE)
        self._build_ui()
        self._start_scan()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Başlık
        title = QLabel("📶  Yakındaki Wi-Fi Ağları")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #f0f6fc;")
        layout.addWidget(title)

        desc = QLabel(
            "RSSI izlemek istediğiniz ağı seçin. "
            "Gerçek adaptör yoksa simülasyon ağları gösterilir."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #8b949e; font-size: 11px;")
        layout.addWidget(desc)

        # Tablo
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["SSID", "Sinyal", "Durum"])
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Fixed
        )
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Fixed
        )
        self.table.setColumnWidth(1, 90)
        self.table.setColumnWidth(2, 90)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(
            self.table.styleSheet() +
            "QTableWidget { alternate-background-color: #0f1318; }"
        )
        self.table.itemSelectionChanged.connect(self._on_selection)
        layout.addWidget(self.table, 1)

        # Durum
        self.status_lbl = QLabel("⟳  Ağlar taranıyor...")
        self.status_lbl.setStyleSheet("color: #8b949e; font-size: 11px;")
        layout.addWidget(self.status_lbl)

        # Butonlar
        btn_row = QHBoxLayout()

        self.refresh_btn = QPushButton("🔄  Yenile")
        self.refresh_btn.clicked.connect(self._start_scan)
        btn_row.addWidget(self.refresh_btn)

        btn_row.addStretch()

        cancel_btn = QPushButton("İptal")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        self.select_btn = QPushButton("✓  Bu Ağı İzle")
        self.select_btn.setObjectName("selectBtn")
        self.select_btn.setEnabled(False)
        self.select_btn.clicked.connect(self._on_select)
        btn_row.addWidget(self.select_btn)

        layout.addLayout(btn_row)

    def _start_scan(self):
        self.status_lbl.setText("⟳  Ağlar taranıyor...")
        self.refresh_btn.setEnabled(False)
        self.table.setRowCount(0)

        self._thread = ScanThread(self._collector)
        self._thread.results_ready.connect(self._on_results)
        self._thread.start()

    def _on_results(self, networks: list):
        self._networks = networks
        self.table.setRowCount(0)

        for net in networks:
            row = self.table.rowCount()
            self.table.insertRow(row)

            ssid_item = QTableWidgetItem(net.get("ssid", "—"))
            ssid_item.setForeground(QBrush(QColor("#c9d1d9")))

            sig = net.get("signal", "N/A")
            sig_item = QTableWidgetItem(str(sig))
            sig_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            # Sinyal gücüne göre renk
            try:
                pct = int(str(sig).replace("%", ""))
                if pct >= 70:
                    sig_color = "#3fb950"
                elif pct >= 40:
                    sig_color = "#ffa657"
                else:
                    sig_color = "#f78166"
                sig_item.setForeground(QBrush(QColor(sig_color)))
            except Exception:
                pass

            status_item = QTableWidgetItem("Kullanılabilir")
            status_item.setForeground(QBrush(QColor("#8b949e")))
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table.setItem(row, 0, ssid_item)
            self.table.setItem(row, 1, sig_item)
            self.table.setItem(row, 2, status_item)

        count = len(networks)
        self.status_lbl.setText(f"✓  {count} ağ bulundu.")
        self.refresh_btn.setEnabled(True)

    def _on_selection(self):
        selected = self.table.selectedItems()
        self.select_btn.setEnabled(bool(selected))

    def _on_select(self):
        rows = self.table.selectedItems()
        if not rows:
            return
        ssid = self.table.item(rows[0].row(), 0).text()
        self.network_selected.emit(ssid)
        self.accept()
