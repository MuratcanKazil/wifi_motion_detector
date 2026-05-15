"""
Ayar Kalıcılığı Modülü
Pencere konumu, boyutu ve kullanıcı tercihlerini JSON olarak kaydeder/yükler
"""

import json
import os
from typing import Any, Dict


_DEFAULT_SETTINGS: Dict[str, Any] = {
    "window": {
        "x": 100,
        "y": 100,
        "width": 1400,
        "height": 900,
        "maximized": False,
    },
    "signal": {
        "ema_alpha": 0.15,
        "motion_threshold": 8.0,
        "sample_interval_ms": 100,
    },
    "ui": {
        "theme": "dark",
        "chart_history_seconds": 30,
        "show_raw_rssi": True,
    },
    "fingerprints": {},   # {room: {mean, std, samples}}
    "network": {
        "target_ssid": "",
        "last_known_ap": "",
    },
}


class SettingsManager:
    """JSON tabanlı basit ayar yöneticisi."""

    def __init__(self, app_name: str = "wifi_motion_detector"):
        # Platform'a göre config dizini belirle
        if os.name == "nt":  # Windows
            base = os.environ.get("APPDATA", os.path.expanduser("~"))
        else:  # Linux / macOS
            base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))

        self._dir = os.path.join(base, app_name)
        self._path = os.path.join(self._dir, "settings.json")
        self._data: Dict[str, Any] = {}
        self._load()

    def _load(self):
        """Ayarları dosyadan yükle, yoksa varsayılanları kullan."""
        import copy
        self._data = copy.deepcopy(_DEFAULT_SETTINGS)

        if os.path.exists(self._path):
            try:
                with open(self._path, encoding="utf-8") as f:
                    saved = json.load(f)
                self._deep_merge(self._data, saved)
            except Exception:
                pass  # Bozuk dosya → varsayılanlar

    def _deep_merge(self, base: dict, override: dict):
        """Override'ı base'e derin birleştir."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    def save(self):
        """Mevcut ayarları diske yaz."""
        os.makedirs(self._dir, exist_ok=True)
        try:
            with open(self._path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get(self, *keys, default=None) -> Any:
        """
        Noktalı yol ile değer al.
        Örnek: settings.get("signal", "ema_alpha")
        """
        node = self._data
        for key in keys:
            if isinstance(node, dict) and key in node:
                node = node[key]
            else:
                return default
        return node

    def set(self, *keys_and_value):
        """
        Noktalı yol ile değer ayarla ve hemen kaydet.
        Örnek: settings.set("signal", "ema_alpha", 0.20)
        """
        if len(keys_and_value) < 2:
            return
        *keys, value = keys_and_value
        node = self._data
        for key in keys[:-1]:
            if key not in node or not isinstance(node[key], dict):
                node[key] = {}
            node = node[key]
        node[keys[-1]] = value
        self.save()

    def save_window_geometry(self, x: int, y: int, w: int, h: int, maximized: bool):
        self._data["window"] = {
            "x": x, "y": y, "width": w, "height": h, "maximized": maximized
        }
        self.save()

    def save_fingerprints(self, fingerprint_data: dict):
        """Fingerprint profillerini kaydet."""
        serializable = {}
        for room, fp in fingerprint_data.items():
            serializable[room] = {
                "mean": fp.mean,
                "std": fp.std,
                "samples": fp.samples,
            }
        self._data["fingerprints"] = serializable
        self.save()

    def load_fingerprints(self) -> dict:
        """Kaydedilmiş fingerprint verilerini döndür."""
        return self._data.get("fingerprints", {})

    @property
    def config_path(self) -> str:
        return self._path
