"""
Ana Pencere
Tüm UI bileşenlerini bir araya getirir
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QSplitter, QStatusBar,
    QFrame, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor

from core.engine import DataEngine
from ui.chart_panel import ChartPanel
from ui.room_panel import RoomPanel
from ui.location_panel import LocationPanel
from ui.calibration_dialog import CalibrationDialog
from ui.export_dialog import ExportDialog
from ui.tray import TrayManager
from ui.network_scanner import NetworkScannerDialog
from ui.history_viewer import HistoryViewerDialog
from core.settings import SettingsManager
from ui.styles import DARK_STYLE


class MainWindow(QMainWindow):
    
    def __init__(self):
        super().__init__()
        self.engine = DataEngine()
        self._last_data = {}
        self.settings = SettingsManager()
        self._tray: TrayManager | None = None
        self._setup_window()
        self._build_ui()
        self._connect_signals()
        self._start_engine()
    
    def _setup_window(self):
        self.setWindowTitle("Wi-Fi Motion Detector — RSSI Analytics")
        self.setMinimumSize(1200, 780)
        # Kayıtlı pencere geometrisini geri yükle
        if hasattr(self, 'settings'):
            w = self.settings.get("window", "width", default=1400)
            h = self.settings.get("window", "height", default=900)
            x = self.settings.get("window", "x", default=100)
            y = self.settings.get("window", "y", default=100)
            self.resize(int(w), int(h))
            self.move(int(x), int(y))
            if self.settings.get("window", "maximized", default=False):
                self.showMaximized()
        else:
            self.resize(1400, 900)
        self.setStyleSheet(DARK_STYLE)
    
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Header
        header = self._build_header()
        main_layout.addWidget(header)
        
        # İçerik alanı
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(12, 8, 12, 8)
        content_layout.setSpacing(10)
        
        # Sol: Grafikler
        left_panel = QFrame()
        left_panel.setObjectName("leftPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        
        self.chart_panel = ChartPanel()
        left_layout.addWidget(self.chart_panel, 3)
        
        self.room_panel = RoomPanel()
        left_layout.addWidget(self.room_panel, 2)
        
        content_layout.addWidget(left_panel, 3)
        
        # Sağ: Konum paneli
        self.location_panel = LocationPanel()
        content_layout.addWidget(self.location_panel, 1)
        
        main_layout.addWidget(content, 1)
        
        # Status bar
        self._build_status_bar()
    
    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(60)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)
        
        # Logo / Başlık
        title_group = QWidget()
        title_layout = QHBoxLayout(title_group)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(10)
        
        icon_label = QLabel("📡")
        icon_label.setFont(QFont("Segoe UI Emoji", 22))
        title_layout.addWidget(icon_label)
        
        title_label = QLabel("Wi-Fi Motion Detector")
        title_label.setObjectName("titleLabel")
        title_layout.addWidget(title_label)
        
        subtitle = QLabel("| RSSI Analytics System")
        subtitle.setObjectName("subtitleLabel")
        title_layout.addWidget(subtitle)
        
        layout.addWidget(title_group)
        layout.addStretch()
        
        # Durum göstergeleri
        self.sim_badge = QLabel("● SİMÜLASYON")
        self.sim_badge.setObjectName("simBadge")
        layout.addWidget(self.sim_badge)
        
        self.motion_badge = QLabel("● HAREKETSİZ")
        self.motion_badge.setObjectName("motionBadgeIdle")
        layout.addWidget(self.motion_badge)
        
        # Butonlar
        self.network_btn = QPushButton("📶  Ağ Seç")
        self.network_btn.setObjectName("secondaryButton")
        self.network_btn.clicked.connect(self._open_network_scanner)
        layout.addWidget(self.network_btn)

        self.history_btn = QPushButton("📈  Geçmiş")
        self.history_btn.setObjectName("secondaryButton")
        self.history_btn.clicked.connect(self._open_history)
        layout.addWidget(self.history_btn)

        self.calibrate_btn = QPushButton("⚙  Kalibrasyon")
        self.calibrate_btn.setObjectName("primaryButton")
        self.calibrate_btn.clicked.connect(self._open_calibration)
        layout.addWidget(self.calibrate_btn)
        
        self.pause_btn = QPushButton("⏸  Durdur")
        self.pause_btn.setObjectName("secondaryButton")
        self.pause_btn.setCheckable(True)
        self.pause_btn.clicked.connect(self._toggle_pause)
        layout.addWidget(self.pause_btn)

        self.export_btn = QPushButton("💾  Dışa Aktar")
        self.export_btn.setObjectName("secondaryButton")
        self.export_btn.clicked.connect(self._open_export)
        layout.addWidget(self.export_btn)
        
        return header
    
    def _build_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.setStyleSheet(
            "QStatusBar { background: #0d1117; color: #8b949e; "
            "border-top: 1px solid #21262d; font-size: 11px; }"
        )
        
        self.status_rssi = QLabel("RSSI: -- dBm")
        self.status_ema = QLabel("EMA: -- dBm")
        self.status_var = QLabel("Var: --")
        self.status_samples = QLabel("Örnekler: 0")
        self.status_mode = QLabel("")
        
        for lbl in [self.status_rssi, self.status_ema, 
                    self.status_var, self.status_samples]:
            self.status_bar.addWidget(lbl)
            sep = QLabel("|")
            sep.setStyleSheet("color: #30363d;")
            self.status_bar.addWidget(sep)
        
        self.status_bar.addPermanentWidget(self.status_mode)
    
    def _connect_signals(self):
        self.engine.data_updated.connect(self._on_data_update)
        self.engine.motion_detected.connect(self._on_motion_change)
        self.engine.error_occurred.connect(self._on_error)
        self.engine.calibration_progress.connect(self._on_calibration_progress)
        # SettingsWidget'a engine referansını bağla
        self.location_panel.settings_widget.set_engine(self.engine)
        # ChartPanel threshold güncellemesini engine'e bağla
        self.location_panel.settings_widget.thr_slider.valueChanged.connect(
            self.chart_panel.update_threshold
        )
    
    def _start_engine(self):
        self.engine.start()
        # Ayarlardan EMA alpha ve threshold yükle
        alpha = self.settings.get("signal", "ema_alpha", default=0.15)
        threshold = self.settings.get("signal", "motion_threshold", default=8.0)
        self.engine.update_ema_alpha(float(alpha))
        self.engine.update_motion_threshold(float(threshold))
        # Slider değerlerini güncelle
        self.location_panel.settings_widget.ema_slider.setValue(int(float(alpha) * 100))
        self.location_panel.settings_widget.thr_slider.setValue(int(float(threshold)))

        if self.engine.is_simulation:
            self.sim_badge.setText("● SİMÜLASYON")
            self.sim_badge.setObjectName("simBadge")
            self.status_mode.setText("⚠ Simülasyon Modu — Gerçek Wi-Fi adaptörü bulunamadı")
        else:
            self.sim_badge.setText("● CANLI")
            self.sim_badge.setObjectName("liveBadge")
            self.status_mode.setText("✓ Gerçek Wi-Fi verisi alınıyor")

        # Sistem tepsisi
        self._tray = TrayManager(self)
    
    @pyqtSlot(dict)
    def _on_data_update(self, data: dict):
        """Tüm UI bileşenlerini güncelle."""
        self._last_data = data
        self.chart_panel.update_data(data)
        self.room_panel.update_data(data)
        self.location_panel.update_data(data)
        
        # Status bar güncelle
        self.status_rssi.setText(f"RSSI: {data['raw']:.1f} dBm")
        self.status_ema.setText(f"EMA: {data['ema']:.1f} dBm")
        self.status_var.setText(f"Var: {data['variance']:.2f}")
        self.status_samples.setText(f"Örnekler: {data['sample_count']:,}")
        # Simülasyon modunda gerçek oda bilgisini göster
        if data.get("is_simulation") and data.get("sim_room"):
            motion_txt = " | ⚡ SIM-HAR." if data.get("sim_motion") else ""
            self.status_mode.setText(
                f"⚠ Simülasyon — Gerçek oda: {data['sim_room']}{motion_txt}"
            )
        # Tepsi tooltip güncelle
        if self._tray:
            self._tray.update_tooltip(
                data.get("best_room", "—"),
                data.get("raw", 0.0),
                data.get("motion", False),
            )
        # Ayarları periyodik kaydet (her 100 örnekte bir)
        if data.get("sample_count", 0) % 100 == 0:
            self.settings.set("signal", "ema_alpha",
                self.location_panel.settings_widget.ema_slider.value() / 100.0)
            self.settings.set("signal", "motion_threshold",
                float(self.location_panel.settings_widget.thr_slider.value()))
    
    @pyqtSlot(bool)
    def _on_motion_change(self, motion: bool):
        if motion:
            self.motion_badge.setObjectName("motionBadgeActive")
            self.motion_badge.setText("⚡ HAREKET VAR")
            # Tepsi bildirimi
            if self._tray and self._last_data:
                best_room = self._last_data.get("best_room", "—")
                best_prob = self._last_data.get("best_prob", 0.0)
                self._tray.notify_motion(best_room, best_prob)
        else:
            self.motion_badge.setObjectName("motionBadgeIdle")
            self.motion_badge.setText("● HAREKETSİZ")
            if self._tray:
                self._tray.notify_idle()
        # Style yenile
        self.motion_badge.style().unpolish(self.motion_badge)
        self.motion_badge.style().polish(self.motion_badge)
    
    @pyqtSlot(str)
    def _on_error(self, msg: str):
        self.status_bar.showMessage(f"Hata: {msg}", 5000)
    
    @pyqtSlot(int, int, str)
    def _on_calibration_progress(self, current: int, total: int, room: str):
        pct = int(100 * current / total) if total > 0 else 0
        self.status_bar.showMessage(
            f"⚙ Kalibrasyon: {room} — {current}/{total} örnek (%{pct})", 0
        )
        if current >= total:
            self.status_bar.showMessage(
                f"✓ {room} kalibrasyonu tamamlandı!", 3000
            )
    
    def _open_calibration(self):
        dialog = CalibrationDialog(self.engine, self)
        dialog.exec()

    def _open_export(self):
        dialog = ExportDialog(self.engine, self._last_data, self)
        dialog.exec()

    def _open_network_scanner(self):
        dialog = NetworkScannerDialog(self.engine.collector, self)
        dialog.network_selected.connect(self._on_network_selected)
        dialog.exec()

    def _on_network_selected(self, ssid: str):
        self.settings.set("network", "target_ssid", ssid)
        self.status_bar.showMessage(f"✓ Hedef ağ seçildi: {ssid}", 4000)
        self.engine.collector.target_ssid = ssid

    def _open_history(self):
        if not self._last_data:
            return
        # Fingerprint verisini ekle
        data_with_fp = dict(self._last_data)
        fp_summary = self.engine.classifier.get_fingerprint_summary()
        fp_dict = {fp["room"]: fp for fp in fp_summary}
        data_with_fp["fingerprint_data"] = {
            fp["room"]: fp["samples"] if isinstance(fp.get("samples"), list)
            else [fp["mean"]] * 10
            for fp in fp_summary
        }
        # Gerçek sample listelerini fingerprint objelerinden al
        for room, fp_obj in self.engine.classifier.fingerprints.items():
            data_with_fp["fingerprint_data"][room] = fp_obj.samples

        dialog = HistoryViewerDialog(data_with_fp, self)
        dialog.show()
    
    def _toggle_pause(self, checked: bool):
        if checked:
            self.engine.pause()
            self.pause_btn.setText("▶  Devam")
        else:
            self.engine.resume()
            self.pause_btn.setText("⏸  Durdur")
    
    def closeEvent(self, event):
        # Pencere geometrisini kaydet
        geom = self.geometry()
        self.settings.save_window_geometry(
            geom.x(), geom.y(), geom.width(), geom.height(),
            self.isMaximized()
        )
        # Fingerprint profillerini kaydet
        if self.engine.classifier.fingerprints:
            self.settings.save_fingerprints(self.engine.classifier.fingerprints)
        if self._tray:
            self._tray.hide()
        self.engine.stop()
        super().closeEvent(event)
