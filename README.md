# Wi-Fi RSSI Tabanlı Hareket Algılama Sistemi

Gerçek zamanlı Wi-Fi sinyal gücü (RSSI) analizi ile oda içi hareket tespiti ve konum tahmini yapan masaüstü uygulaması.

---

## 🚀 Kurulum

### Gereksinimler
- Python 3.9+
- Bir Wi-Fi adaptörü (yoksa otomatik simülasyon moduna geçer)

### Adım 1: Sanal ortam oluştur
```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate.bat       # Windows
```

### Adım 2: Bağımlılıkları yükle
```bash
pip install -r requirements.txt
```

### Adım 3: Uygulamayı çalıştır
```bash
python main.py
```

---

## 🖥️ Arayüz Bileşenleri

| Panel | Açıklama |
|-------|----------|
| **Üst** | Gerçek zamanlı RSSI (ham + EMA filtrelenmiş) grafiği |
| **Alt-Sol** | Hareket Enerjisi (Varyans) grafiği |
| **Orta** | Oda kat planı — anlık aktiviteye göre renklenir |
| **Sağ** | Konum olasılıkları, hareket göstergesi, sinyal istatistikleri |

---

## ⚙️ Özellikler

### Sinyal İşleme
- **EMA Filtresi**: Gürültüyü yumuşatmak için üstel hareketli ortalama
- **Varyans Tabanlı Hareket Tespiti**: Kayan pencere varyansı eşik aşarsa hareket algılanır
- **Hysteresis**: Titreşimi önlemek için çift eşik (giriş/çıkış)

### Konum Sınıflandırma
- **Wi-Fi Fingerprinting**: Her oda için RSSI profili (mean + std)
- **Bayesian Sınıflandırma**: Prior + likelihood ile posterior hesaplama
- **Temporal Smoothing**: Kararlılık için son tahminlerle ağırlıklı ortalama

### Kalibrasyon
1. "⚙ Kalibrasyon" butonuna bas
2. Kalibre etmek istediğin odaya git
3. O odanın butonuna bas ve ~3 saniye bekle
4. Tüm odalar için tekrarla
5. Veya "Demo Verileri Yükle" ile hemen başla

---

## 🎛️ Parametre Ayarları

| Parametre | Varsayılan | Açıklama |
|-----------|-----------|----------|
| EMA α | 0.15 | Küçük = daha fazla yumuşatma, büyük = daha hızlı tepki |
| Eşik | 8.0 | Hareket algılama için varyans eşiği |

---

## 📡 Wi-Fi Adaptör Desteği

| İşletim Sistemi | Araç |
|-----------------|------|
| Linux | `iwconfig` veya `iw` |
| macOS | `airport` |
| Windows | `netsh wlan` |

Adaptör bulunamazsa uygulama otomatik olarak gerçekçi simülasyon moduna geçer.

---

## 🏗️ Proje Yapısı

```
wifi_motion_detector/
├── main.py                 # Giriş noktası
├── requirements.txt
├── core/
│   ├── collector.py        # RSSI veri toplama
│   ├── processor.py        # EMA + varyans + hareket algılama
│   ├── fingerprint.py      # Fingerprinting + Bayesian sınıflandırma
│   └── engine.py           # Ana veri motoru (QThread)
└── ui/
    ├── main_window.py      # Ana pencere
    ├── chart_panel.py      # Gerçek zamanlı grafikler
    ├── room_panel.py       # Oda ısı haritası
    ├── location_panel.py   # Konum olasılıkları
    ├── calibration_dialog.py # Kalibrasyon diyalogu
    └── styles.py           # Karanlık tema
```
