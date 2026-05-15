"""
Wi-Fi RSSI Veri Toplama Modülü
Gerçek Wi-Fi sinyali veya simülasyon modunda çalışır
"""

import subprocess
import platform
import random
import math
import time
import re
from typing import Optional


class RSSICollector:
    """
    Wi-Fi RSSI değerlerini toplar.
    Gerçek adaptör yoksa akıllı simülasyon moduna geçer.
    """
    
    def __init__(self):
        self.system = platform.system()
        self.simulation_mode = False
        self.target_ssid = None
        self._sim_state = {
            "base_rssi": -65,
            "phase": 0,
            "motion_active": False,
            "motion_timer": 0,
            "current_room": "Oturma Odası",
            "room_rssi": {
                "Mutfak": -72,
                "Yatak Odası": -58,
                "Koridor": -68,
                "Oturma Odası": -62,
            }
        }
        self._check_availability()
    
    def _check_availability(self):
        """Gerçek Wi-Fi erişimi kontrol et, yoksa simülasyon moduna geç."""
        try:
            result = self._get_real_rssi()
            if result is None:
                self.simulation_mode = True
        except Exception:
            self.simulation_mode = True
    
    def _get_real_rssi(self) -> Optional[float]:
        """İşletim sistemine göre gerçek RSSI değeri al."""
        try:
            if self.system == "Linux":
                return self._get_rssi_linux()
            elif self.system == "Darwin":
                return self._get_rssi_macos()
            elif self.system == "Windows":
                return self._get_rssi_windows()
        except Exception:
            pass
        return None
    
    def _get_rssi_linux(self) -> Optional[float]:
        """Linux'ta iwconfig veya iw ile RSSI al."""
        try:
            result = subprocess.run(
                ["iwconfig"], capture_output=True, text=True, timeout=2
            )
            match = re.search(r"Signal level=(-\d+)", result.stdout)
            if match:
                return float(match.group(1))
            
            # iw komutu dene
            result = subprocess.run(
                ["iw", "dev"], capture_output=True, text=True, timeout=2
            )
            interfaces = re.findall(r"Interface (\w+)", result.stdout)
            for iface in interfaces:
                result2 = subprocess.run(
                    ["iw", iface, "station", "dump"],
                    capture_output=True, text=True, timeout=2
                )
                match = re.search(r"signal:\s+(-\d+)", result2.stdout)
                if match:
                    return float(match.group(1))
        except Exception:
            pass
        return None
    
    def _get_rssi_macos(self) -> Optional[float]:
        """macOS'ta airport komutu ile RSSI al."""
        try:
            airport_path = (
                "/System/Library/PrivateFrameworks/Apple80211.framework"
                "/Versions/Current/Resources/airport"
            )
            result = subprocess.run(
                [airport_path, "-I"], capture_output=True, text=True, timeout=2
            )
            match = re.search(r"agrCtlRSSI:\s+(-\d+)", result.stdout)
            if match:
                return float(match.group(1))
        except Exception:
            pass
        return None
    
    def _get_rssi_windows(self) -> Optional[float]:
        """
        Windows'ta RSSI al.
        Once pywifi dener (gercek dBm), basarisiz olursa netsh ile yuzdeden dBm'e cevirir.
        pywifi kurulumu: pip install pywifi comtypes
        """
        # --- Yontem 1: pywifi (gercek dBm degeri) ---
        try:
            import pywifi
            wifi = pywifi.PyWiFi()
            iface = wifi.interfaces()[0]
            iface.scan()
            time.sleep(0.1)
            results = iface.scan_results()
            if results:
                if self.target_ssid:
                    for r in results:
                        if r.ssid == self.target_ssid:
                            return float(r.signal)
                best = max(results, key=lambda r: r.signal)
                return float(best.signal)
        except Exception:
            pass

        # --- Yontem 2: netsh (yuzde -> dBm donusumu) ---
        try:
            for enc in ("cp1254", "utf-8", "cp1252"):
                try:
                    result = subprocess.run(
                        ["netsh", "wlan", "show", "interfaces"],
                        capture_output=True, text=True, timeout=3,
                        encoding=enc, errors="ignore"
                    )
                    match = re.search(
                        r"(?:Signal|Sinyal)\s*:\s*(\d+)\s*%",
                        result.stdout, re.IGNORECASE
                    )
                    if match:
                        percent = int(match.group(1))
                        rssi = (percent / 2) - 100
                        return float(rssi)
                except Exception:
                    continue
        except Exception:
            pass

        return None
    
    def _get_simulated_rssi(self) -> float:
        """
        Gerçekçi RSSI simülasyonu.
        Oda değişimleri, hareket periyotları ve gürültü içerir.
        """
        state = self._sim_state
        state["phase"] += 0.05
        
        # Her 8 saniyede bir hareket simüle et
        state["motion_timer"] += 1
        if state["motion_timer"] > 160:  # ~8 saniye (50ms interval)
            state["motion_timer"] = 0
            state["motion_active"] = not state["motion_active"]
            
            # Hareketsizken oda değiştir
            if not state["motion_active"]:
                rooms = list(state["room_rssi"].keys())
                state["current_room"] = random.choice(rooms)
        
        base = state["room_rssi"][state["current_room"]]
        
        # Sinüzoidal dalgalanma (multipath fading)
        wave = 3 * math.sin(state["phase"]) + 1.5 * math.sin(state["phase"] * 2.3)
        
        # Hareket varsa daha yüksek varyans
        if state["motion_active"]:
            noise = random.gauss(0, 4.5)
            burst = random.choice([0, 0, 0, random.uniform(-8, 8)])
        else:
            noise = random.gauss(0, 1.2)
            burst = 0
        
        rssi = base + wave + noise + burst
        return max(-95, min(-30, rssi))
    
    def get_rssi(self) -> float:
        """RSSI değerini döndür (gerçek veya simüle)."""
        if self.simulation_mode:
            return self._get_simulated_rssi()
        
        real_value = self._get_real_rssi()
        if real_value is not None:
            return real_value
        
        # Gerçek değer alınamazsa simülasyona geç
        self.simulation_mode = True
        return self._get_simulated_rssi()
    
    def get_available_networks(self) -> list:
        """Yakin cevre Wi-Fi aglarini listele. pywifi varsa gercek sinyal gucuyle, yoksa netsh ile."""
        networks = []

        # --- pywifi (Windows + Linux + macOS) ---
        try:
            import pywifi
            wifi = pywifi.PyWiFi()
            iface = wifi.interfaces()[0]
            iface.scan()
            time.sleep(1.5)
            results = iface.scan_results()
            for r in results:
                ssid = r.ssid.strip()
                if ssid:
                    networks.append({
                        "ssid": ssid,
                        "signal": f"{r.signal} dBm",
                        "signal_raw": r.signal,
                    })
            # Sinyal gucune gore sirala
            networks.sort(key=lambda x: x.get("signal_raw", -100), reverse=True)
            if networks:
                return networks
        except Exception:
            pass

        # --- Linux: nmcli ---
        if self.system == "Linux":
            try:
                result = subprocess.run(
                    ["nmcli", "-t", "-f", "SSID,SIGNAL", "dev", "wifi"],
                    capture_output=True, text=True, timeout=4
                )
                for line in result.stdout.strip().split("\n"):
                    parts = line.split(":")
                    if len(parts) >= 2 and parts[0]:
                        networks.append({"ssid": parts[0], "signal": parts[1] + "%"})
            except Exception:
                pass

        # --- Windows: netsh ---
        elif self.system == "Windows":
            try:
                for enc in ("cp1254", "utf-8", "cp1252"):
                    try:
                        result = subprocess.run(
                            ["netsh", "wlan", "show", "networks", "mode=bssid"],
                            capture_output=True, text=True, timeout=4,
                            encoding=enc, errors="ignore"
                        )
                        ssids = re.findall(r"SSID\s+\d+\s*:\s*(.+)", result.stdout)
                        if ssids:
                            networks = [{"ssid": s.strip(), "signal": "N/A"} for s in ssids if s.strip()]
                            break
                    except Exception:
                        continue
            except Exception:
                pass

        # --- Hicbir sey bulunamazsa: simülasyon ---
        if not networks:
            networks = [
                {"ssid": "HomeNetwork_5G", "signal": "-55 dBm"},
                {"ssid": "MyRouter_2.4G",  "signal": "-68 dBm"},
                {"ssid": "Office_WiFi",    "signal": "-75 dBm"},
            ]
        return networks
    
    @property
    def is_simulation(self) -> bool:
        return self.simulation_mode
    
    @property
    def current_sim_room(self) -> str:
        """Simülasyonda mevcut oda (debug için)."""
        return self._sim_state.get("current_room", "Bilinmiyor")
    
    @property
    def sim_motion_active(self) -> bool:
        """Simülasyonda hareket aktif mi?"""
        return self._sim_state.get("motion_active", False)
