@echo off
cd /d "%~dp0"
echo ============================================
echo   MONEY PLUG - lancement
echo ============================================
echo.

rem --- Trouver Python (py launcher sinon python) ---
set "PYEXE="
where py >nul 2>nul && set "PYEXE=py"
if not defined PYEXE ( where python >nul 2>nul && set "PYEXE=python" )
if not defined PYEXE (
  echo [ERREUR] Python n'est pas installe ou pas dans le PATH.
  echo Installe-le depuis https://www.python.org/downloads/
  echo et COCHE "Add python.exe to PATH" pendant l'installation.
  echo Puis relance ce fichier.
  pause
  exit /b 1
)
echo Python detecte : %PYEXE%
echo.

rem --- Installer la dependance (requests) si besoin ---
echo Verification de la dependance (requests)...
%PYEXE% -m pip install --quiet --user requests
echo.

rem --- Lancer Money Plug (vrais matchs du jour) ---
%PYEXE% -m money_plug.main --out money_plug_coupon.html

rem --- Ouvrir le coupon ---
if exist money_plug_coupon.html start "" money_plug_coupon.html
echo.
echo Termine. Ferme cette fenetre quand tu veux.
pause
