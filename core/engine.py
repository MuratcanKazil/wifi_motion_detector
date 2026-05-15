"""
Veri Motoru
Toplama, işleme ve sınıflandırmayı koordine eden ana motor
"""

import time
from collections import deque
from typing import Dict, List, Optional, Callable
from PyQt6.QtCore import QThread, pyqtSignal, QMutex, QMutexLocker

from core.collector import RSSICollector
from core.processor import SignalProcessor
from core.fingerprint import LocationClassifier, ROOMS


class DataEngine(QThread):
    """
    Ana veri motoru. QThread olarak çalışır.
    Periyodik olarak RSSI okur, işler ve UI'a sinyal gönderir.
    """
    
    # Qt sinyalleri
    data_updated = pyqtSignal(dict)       # Ana veri güncellemesi
    motion_detected = pyqtSignal(bool)    # Hareket durumu değişti
    calibration_progress = pyqtSignal(int, int, str)  # (current, total, room)
    error_occurred = pyqtSignal(str)      # Hata mesajı
    
    # Örnekleme aralığı (ms)
    SAMPLE_INTERVAL_MS = 100  # 10 Hz
    HISTORY_SIZE = 300  # 30 saniye veri
    
    def __init__(self):
        super().__init__()
        
        self.collector = RSSICollector()
        self.processor = SignalProcessor(
            ema_alpha=0.15,
            variance_window=20,
            motion_threshold=8.0
        )
        self.classifier = LocationClassifier()
        
        # Geçmiş veriler
        self._raw_history = deque(maxlen=self.HISTORY_SIZE)
        self._ema_history = deque(maxlen=self.HISTORY_SIZE)
        self._variance_history = deque(maxlen=self.HISTORY_SIZE)
        self._time_history = deque(maxlen=self.HISTORY_SIZE)
        self._classification_window = deque(maxlen=30)  # 3 saniye pencere
        
        # Durum
        self._running = False
        self._paused = False
        self._mutex = QMutex()
        self._last_motion_state = False
        self._start_time = time.time()
        
        # Demo parmak izlerini yükle
        self.classifier.load_demo_fingerprints()
    
    def run(self):
        """Ana döngü."""
        self._running = True
        self._start_time = time.time()
        
        while self._running:
            if not self._paused:
                try:
                    self._collect_and_process()
                except Exception as e:
                    self.error_occurred.emit(str(e))
            
            self.msleep(self.SAMPLE_INTERVAL_MS)
    
    def _collect_and_process(self):
        """Tek bir ölçüm döngüsü."""
        # RSSI oku
        raw_rssi = self.collector.get_rssi()
        elapsed = time.time() - self._start_time
        
        # İşle
        result = self.processor.process(raw_rssi)
        
        # Sınıflandırma penceresi
        self._classification_window.append(result["ema"])
        
        # Konum sınıflandır
        if self.classifier.is_ready and len(self._classification_window) >= 5:
            probabilities = self.classifier.classify(
                list(self._classification_window)
            )
        else:
            probabilities = {room: 1.0 / len(ROOMS) for room in ROOMS}
        
        best_room, best_prob = self.classifier.get_best_room(probabilities)
        
        # Geçmişe kaydet
        with QMutexLocker(self._mutex):
            self._raw_history.append(raw_rssi)
            self._ema_history.append(result["ema"])
            self._variance_history.append(result["variance"])
            self._time_history.append(elapsed)
        
        # Kalibrasyon devam ediyor mu?
        if self.classifier.is_calibrating:
            count = self.classifier.add_calibration_sample(raw_rssi)
            total = self.classifier._calibration_required
            room = self.classifier.calibrating_room
            self.calibration_progress.emit(count, total, room)
            
            if count >= total:
                self.classifier.finish_calibration()
        
        # Hareket durumu değişti mi?
        current_motion = result["motion"]
        if current_motion != self._last_motion_state:
            self._last_motion_state = current_motion
            self.motion_detected.emit(current_motion)
        
        # Simülasyon debug bilgisi
        sim_room = self.collector.current_sim_room if self.collector.is_simulation else ""
        sim_motion = self.collector.sim_motion_active if self.collector.is_simulation else False

        # UI güncelle
        self.data_updated.emit({
            "raw": raw_rssi,
            "ema": result["ema"],
            "variance": result["variance"],
            "motion": result["motion"],
            "motion_energy": result["motion_energy"],
            "elapsed": elapsed,
            "raw_history": list(self._raw_history),
            "ema_history": list(self._ema_history),
            "variance_history": list(self._variance_history),
            "time_history": list(self._time_history),
            "probabilities": probabilities,
            "best_room": best_room,
            "best_prob": best_prob,
            "is_simulation": self.collector.is_simulation,
            "sim_room": sim_room,
            "sim_motion": sim_motion,
            "stats": self.processor.get_recent_stats(),
            "motion_ratio": self.processor.motion_ratio,
            "sample_count": self.processor.total_samples,
            "calibrated_rooms": self.classifier.calibrated_rooms,
            "motion_events": self.processor.motion_events,
        })
    
    def stop(self):
        self._running = False
        self.wait(2000)
    
    def pause(self):
        self._paused = True
    
    def resume(self):
        self._paused = False
    
    def update_ema_alpha(self, alpha: float):
        self.processor.update_ema_alpha(alpha)
    
    def update_motion_threshold(self, threshold: float):
        self.processor.update_motion_threshold(threshold)
    
    def start_room_calibration(self, room: str):
        self.classifier.start_calibration(room)
    
    def cancel_calibration(self):
        self.classifier.cancel_calibration()
    
    @property
    def calibrated_rooms(self) -> List[str]:
        return self.classifier.calibrated_rooms
    
    @property
    def is_simulation(self) -> bool:
        return self.collector.is_simulation
