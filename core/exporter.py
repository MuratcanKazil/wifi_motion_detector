"""
Veri Dışa Aktarma Modülü
RSSI geçmişini CSV ve JSON olarak kaydeder
"""

import csv
import json
import os
from datetime import datetime
from typing import List, Dict, Any


class DataExporter:
    """RSSI verilerini dosyaya kaydeder."""

    def __init__(self, output_dir: str = "."):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def _timestamp(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def export_csv(
        self,
        time_history: List[float],
        raw_history: List[float],
        ema_history: List[float],
        variance_history: List[float],
        filename: str = "",
    ) -> str:
        """RSSI geçmişini CSV dosyasına yazar."""
        if not filename:
            filename = f"rssi_log_{self._timestamp()}.csv"
        path = os.path.join(self.output_dir, filename)

        rows = zip(time_history, raw_history, ema_history, variance_history)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["time_s", "raw_rssi_dbm", "ema_rssi_dbm", "variance"])
            for t, r, e, v in rows:
                writer.writerow([f"{t:.3f}", f"{r:.2f}", f"{e:.2f}", f"{v:.4f}"])

        return path

    def export_json(
        self,
        data_snapshot: Dict[str, Any],
        fingerprints: List[Dict],
        filename: str = "",
    ) -> str:
        """Anlık veri ve parmak izlerini JSON'a kaydeder."""
        if not filename:
            filename = f"rssi_snapshot_{self._timestamp()}.json"
        path = os.path.join(self.output_dir, filename)

        payload = {
            "exported_at": datetime.now().isoformat(),
            "snapshot": {
                k: v
                for k, v in data_snapshot.items()
                if not isinstance(v, list)  # geçmiş dizileri atla
            },
            "fingerprints": fingerprints,
        }

        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        return path
