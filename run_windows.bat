@echo off
cd /d "%~dp0"
python -m money_plug.main
echo.
echo Rapport genere. Ouverture...
start "" money_plug_coupon.html
pause
