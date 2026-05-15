"""
Sinyal İşleme Modülü
EMA filtresi, varyans hesaplama ve hareket algılama
"""

import numpy as np
from collections import deque
from typing import Tuple, Optional


class SignalProcessor:
    """
    RSSI sinyalini işleyen modül.
    - EMA (Exponential Moving Average) filtresi
    - Kayan pencere varyansı
    - Hareket algılama eşiği
    """
    
    def __init__(
        self,
        ema_alpha: float = 0.15,
        variance_window: int = 20,
        motion_threshold: float = 8.0
    ):
        """
        Args:
            ema_alpha: EMA katsayısı (0-1). Küçük = daha fazla yumuşatma.
            variance_window: Varyans hesabı için kayan pencere boyutu.
            motion_threshold: Hareket algılama için varyans eşiği.
        """
        self.ema_alpha = ema_alpha
        self.variance_window = variance_window
        self.motion_threshold = motion_threshold
        
        # Durum değişkenleri
        self._ema_value: Optional[float] = None
        self._raw_window = deque(maxlen=variance_window)
        self._ema_window = deque(maxlen=variance_window)
        self._variance_history = deque(maxlen=200)
        self._motion_history = deque(maxlen=200)
        
        # Hareket algılama için hysteresis (titreşimi önler)
        self._motion_active = False
        self._motion_enter_threshold = motion_threshold
        self._motion_exit_threshold = motion_threshold * 0.6
        self._motion_duration = 0
        
        # İstatistikler
        self.total_samples = 0
        self.motion_events = 0
    
    def update_ema_alpha(self, alpha: float):
        """EMA katsayısını güncelle."""
        self.ema_alpha = max(0.01, min(0.99, alpha))
    
    def update_motion_threshold(self, threshold: float):
        """Hareket eşiğini güncelle."""
        self.motion_threshold = threshold
        self._motion_enter_threshold = threshold
        self._motion_exit_threshold = threshold * 0.6
    
    def process(self, raw_rssi: float) -> dict:
        """
        Ham RSSI değerini işle.
        
        Returns:
            dict: {
                'raw': ham değer,
                'ema': filtrelenmiş değer,
                'variance': kayan varyans,
                'motion': hareket var mı (bool),
                'motion_energy': normalize edilmiş enerji (0-1)
            }
        """
        self.total_samples += 1
        
        # EMA hesapla
        if self._ema_value is None:
            self._ema_value = raw_rssi
        else:
            self._ema_value = (
                self.ema_alpha * raw_rssi + 
                (1 - self.ema_alpha) * self._ema_value
            )
        
        # Pencerelere ekle
        self._raw_window.append(raw_rssi)
        self._ema_window.append(self._ema_value)
        
        # Varyans hesapla (EMA üzerinden residuals)
        if len(self._raw_window) >= 3:
            residuals = [
                r - e for r, e in zip(self._raw_window, self._ema_window)
            ]
            variance = float(np.var(residuals))
        else:
            variance = 0.0
        
        self._variance_history.append(variance)
        
        # Hareket algılama (hysteresis ile)
        prev_motion = self._motion_active
        if not self._motion_active:
            if variance > self._motion_enter_threshold:
                self._motion_active = True
                self.motion_events += 1
                self._motion_duration = 0
        else:
            self._motion_duration += 1
            # En az 3 sample hareket onayı
            if variance < self._motion_exit_threshold and self._motion_duration > 3:
                self._motion_active = False
        
        self._motion_history.append(1 if self._motion_active else 0)
        
        # Normalize motion energy (0-1)
        max_expected_variance = self._motion_enter_threshold * 3
        motion_energy = min(1.0, variance / max_expected_variance)
        
        return {
            "raw": raw_rssi,
            "ema": self._ema_value,
            "variance": variance,
            "motion": self._motion_active,
            "motion_energy": motion_energy,
        }
    
    def get_variance_history(self) -> list:
        return list(self._variance_history)
    
    def get_motion_history(self) -> list:
        return list(self._motion_history)
    
    def get_recent_stats(self, n: int = 50) -> dict:
        """Son N sample için istatistikler."""
        if len(self._raw_window) == 0:
            return {"mean": 0, "std": 0, "min": 0, "max": 0}
        
        data = list(self._raw_window)[-n:]
        return {
            "mean": float(np.mean(data)),
            "std": float(np.std(data)),
            "min": float(np.min(data)),
            "max": float(np.max(data)),
        }
    
    @property
    def current_ema(self) -> float:
        return self._ema_value or 0.0
    
    @property
    def motion_active(self) -> bool:
        return self._motion_active
    
    @property
    def motion_ratio(self) -> float:
        """Son 100 sample'daki hareket oranı."""
        if not self._motion_history:
            return 0.0
        recent = list(self._motion_history)[-100:]
        return sum(recent) / len(recent)
