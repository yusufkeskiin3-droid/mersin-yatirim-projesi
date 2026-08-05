@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo Proje Bolgesi Krokisi modulu ekleniyor...
python Proje_Krokisi_Modulu_Ekle.py
if errorlevel 1 (
    echo.
    echo Python komutu bulunamadiysa su komutu deneyin:
    echo py Proje_Krokisi_Modulu_Ekle.py
    echo.
    pause
)
