@echo off
chcp 65001 > nul
cd /d "%~dp0"
echo Enerjisa SPARK sol menu duzeltmesi uygulanıyor...
python Enerjisa_SPARK_Sol_Menu_Duzeltme.py
if errorlevel 1 (
    echo.
    echo Python komutu bulunamadiysa asagidaki komutu deneyin:
    echo py Enerjisa_SPARK_Sol_Menu_Duzeltme.py
    echo.
    pause
)
