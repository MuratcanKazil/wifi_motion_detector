@echo off
:: ─────────────────────────────────────────────────────
:: Wi-Fi Motion Detector — Windows Başlatıcı
:: ─────────────────────────────────────────────────────

cd /d "%~dp0"

set VENV=%~dp0.venv

:: Sanal ortam yoksa oluştur
if not exist "%VENV%\Scripts\activate.bat" (
    echo Sanal ortam olusturuluyor...
    python -m venv "%VENV%"
)

:: Aktifleştir
call "%VENV%\Scripts\activate.bat"

:: Bağımlılıkları yükle
python -c "import PyQt6" 2>nul || (
    echo Bagimliliklar yukleniyor...
    pip install -q -r requirements.txt
)

:: Başlat
echo Wi-Fi Motion Detector baslatiliyor...
python main.py
pause
