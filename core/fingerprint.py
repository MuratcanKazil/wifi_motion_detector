"""
Konum Parmakizi (Fingerprinting) Modülü
Her oda için RSSI profili oluşturur ve anlık veriyle karşılaştırır
"""

import numpy as np
from collections import deque
from typing import Dict, List, Optional, Tuple


ROOMS = ["Mutfak", "Yatak Odası", "Koridor", "Oturma Odası"]

ROOM_ICONS = {
    "Mutfak": "🍳",
    "Yatak Odası": "🛏",
    "Koridor": "🚪",
    "Oturma Odası": "🛋",
}

ROOM_COLORS = {
    "Mutfak": "#FF6B35",
    "Yatak Odası": "#4ECDC4",
    "Koridor": "#45B7D1",
    "Oturma Odası": "#96E6A1",
}


class Fingerprint:
    """Bir odanın RSSI parmak izi."""
    
    def __init__(self, room_name: str, samples: List[float]):
        self.room_name = room_name
        self.samples = samples
        self.mean = float(np.mean(samples))
        self.std = float(np.std(samples)) if len(samples) > 1 else 3.0
        self.min_val = float(np.min(samples))
        self.max_val = float(np.max(samples))
        # Histogram için bins
        self.hist, self.bin_edges = np.histogram(
            samples, bins=min(10, len(samples)), density=True
        )
    
    def likelihood(self, rssi_value: float) -> float:
        """
        Bu parmak izine göre verilen RSSI değerinin olasılığı.
        Gaussian PDF kullanır.
        """
        std = max(self.std, 2.0)  # Minimum std
        exponent = -0.5 * ((rssi_value - self.mean) / std) ** 2
        prob = np.exp(exponent) / (std * np.sqrt(2 * np.pi))
        return float(prob)
    
    def distance(self, rssi_value: float) -> float:
        """Ortalamadan normalize edilmiş uzaklık."""
        std = max(self.std, 2.0)
        return abs(rssi_value - self.mean) / std
    
    def __repr__(self):
        return (
            f"Fingerprint({self.room_name}: "
            f"mean={self.mean:.1f}, std={self.std:.1f})"
        )


class LocationClassifier:
    """
    Konum sınıflandırıcı.
    Kalibrasyon verisiyle parmak izi oluşturur,
    sonra Bayesian benzeri sınıflandırma yapar.
    """
    
    def __init__(self):
        self.fingerprints: Dict[str, Fingerprint] = {}
        self._recent_predictions = deque(maxlen=10)
        self._prior = {}  # Bayesian prior (eşit dağılım)
        
        # Kalibrasyon durumu
        self._calibrating_room: Optional[str] = None
        self._calibration_samples: List[float] = []
        self._calibration_required = 30  # Her oda için min sample sayısı
    
    def start_calibration(self, room_name: str):
        """Bir oda için kalibrasyon başlat."""
        self._calibrating_room = room_name
        self._calibration_samples = []
    
    def add_calibration_sample(self, rssi: float) -> int:
        """
        Kalibrasyon örneği ekle.
        Returns: Toplanan örnek sayısı
        """
        if self._calibrating_room is None:
            return 0
        self._calibration_samples.append(rssi)
        return len(self._calibration_samples)
    
    def finish_calibration(self) -> bool:
        """
        Kalibrasyonu tamamla ve parmak izi oluştur.
        Returns: Başarılı mı?
        """
        if (
            self._calibrating_room is None or
            len(self._calibration_samples) < 5
        ):
            return False
        
        self.fingerprints[self._calibrating_room] = Fingerprint(
            self._calibrating_room,
            self._calibration_samples.copy()
        )
        
        # Prior'ı güncelle (eşit dağılım)
        n = len(self.fingerprints)
        self._prior = {room: 1.0 / n for room in self.fingerprints}
        
        self._calibrating_room = None
        self._calibration_samples = []
        return True
    
    def cancel_calibration(self):
        """Kalibrasyonu iptal et."""
        self._calibrating_room = None
        self._calibration_samples = []
    
    @property
    def calibration_progress(self) -> Tuple[int, int]:
        """(toplanan, gerekli) tuple."""
        return (
            len(self._calibration_samples),
            self._calibration_required
        )
    
    @property
    def is_calibrating(self) -> bool:
        return self._calibrating_room is not None
    
    @property
    def calibrating_room(self) -> Optional[str]:
        return self._calibrating_room
    
    @property
    def calibrated_rooms(self) -> List[str]:
        return list(self.fingerprints.keys())
    
    @property
    def is_ready(self) -> bool:
        """En az 2 oda kalibre edildi mi?"""
        return len(self.fingerprints) >= 2
    
    def classify(self, rssi_window: List[float]) -> Dict[str, float]:
        """
        RSSI penceresine göre konum olasılıklarını hesapla.
        
        Args:
            rssi_window: Son N RSSI değerleri
            
        Returns:
            {oda_adı: olasılık} dict (toplam ≈ 1.0)
        """
        if not self.fingerprints or not rssi_window:
            return {room: 1.0 / len(ROOMS) for room in ROOMS}
        
        # Pencere ortalaması
        window_mean = float(np.mean(rssi_window))
        
        # Her oda için likelihood
        likelihoods = {}
        for room, fp in self.fingerprints.items():
            likelihoods[room] = fp.likelihood(window_mean)
        
        # Prior ile çarp (Bayes)
        posterior = {}
        for room in self.fingerprints:
            prior = self._prior.get(room, 1.0 / len(self.fingerprints))
            posterior[room] = likelihoods[room] * prior
        
        # Normalize
        total = sum(posterior.values())
        if total > 0:
            posterior = {r: v / total for r, v in posterior.items()}
        else:
            posterior = {r: 1.0 / len(posterior) for r in posterior}
        
        # Kalibre edilmemiş odaları düşük olasılıkla ekle
        uncalibrated = [r for r in ROOMS if r not in posterior]
        base_prob = 0.02  # %2 artık olasılık
        
        if uncalibrated:
            scale = 1.0 - base_prob * len(uncalibrated)
            posterior = {r: v * scale for r, v in posterior.items()}
            for room in uncalibrated:
                posterior[room] = base_prob
        
        # Temporal smoothing (son tahminlerle karıştır)
        self._recent_predictions.append(posterior.copy())
        
        if len(self._recent_predictions) >= 3:
            smoothed = {}
            for room in ROOMS:
                vals = [p.get(room, 0) for p in self._recent_predictions]
                # Ağırlıklı ortalama (son değer daha önemli)
                weights = np.linspace(0.5, 1.0, len(vals))
                smoothed[room] = float(np.average(vals, weights=weights))
            # Normalize
            total = sum(smoothed.values())
            if total > 0:
                posterior = {r: v / total for r, v in smoothed.items()}
        
        return posterior
    
    def get_best_room(self, probabilities: Dict[str, float]) -> Tuple[str, float]:
        """En yüksek olasılıklı odayı döndür."""
        if not probabilities:
            return (ROOMS[0], 0.25)
        best = max(probabilities.items(), key=lambda x: x[1])
        return best
    
    def load_demo_fingerprints(self):
        """Demo/test için varsayılan parmak izleri yükle."""
        demo_data = {
            "Mutfak": np.random.normal(-72, 4, 50).tolist(),
            "Yatak Odası": np.random.normal(-58, 3, 50).tolist(),
            "Koridor": np.random.normal(-68, 5, 50).tolist(),
            "Oturma Odası": np.random.normal(-62, 3.5, 50).tolist(),
        }
        for room, samples in demo_data.items():
            self.fingerprints[room] = Fingerprint(room, samples)
        
        n = len(self.fingerprints)
        self._prior = {room: 1.0 / n for room in self.fingerprints}
    
    def get_fingerprint_summary(self) -> List[dict]:
        """Tüm parmak izleri için özet bilgi."""
        result = []
        for room, fp in self.fingerprints.items():
            result.append({
                "room": room,
                "mean": fp.mean,
                "std": fp.std,
                "samples": len(fp.samples),
                "range": (fp.min_val, fp.max_val),
            })
        return result
