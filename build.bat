@echo off
rem Build ZKPresence.exe (single file) on Windows.
rem Usage:  build.bat              (runs the tests first, then builds)
rem         build.bat --sans-tests (skips the tests)
rem Result: dist\ZKPresence.exe
setlocal
chcp 65001 >nul
cd /d "%~dp0"

rem --- Find Python 3.11+ (3.12 preferred) -----------------------------------
set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY (py -3 --version >nul 2>&1 && set "PY=py -3")
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY goto :nopython
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" || goto :oldpython
echo [1/4] Python : & %PY% --version

rem --- Build environment (separate from any dev venv) ------------------------
if not exist ".venv-build\Scripts\python.exe" (
    echo [2/4] Creation de l'environnement .venv-build ...
    %PY% -m venv .venv-build || goto :fail
)
set "VPY=.venv-build\Scripts\python.exe"
echo [2/4] Installation des dependances ...
"%VPY%" -m pip install --upgrade pip --quiet || goto :fail
"%VPY%" -m pip install -r requirements-build.txt --quiet || goto :fail

rem --- Tests -----------------------------------------------------------------
if /i "%~1"=="--sans-tests" (
    echo [3/4] Tests ignores.
) else (
    echo [3/4] Tests ...
    set "QT_QPA_PLATFORM=offscreen"
    "%VPY%" -m pytest -q || goto :testfail
    set "QT_QPA_PLATFORM="
)

rem --- Build -----------------------------------------------------------------
echo [4/4] Construction de ZKPresence.exe ...
"%VPY%" -m PyInstaller packaging\zkreport.spec --clean --noconfirm --log-level WARN || goto :fail
if not exist "dist\ZKPresence.exe" goto :fail

echo.
echo  Termine : %CD%\dist\ZKPresence.exe
echo  Copiez ce fichier sur le poste du client et double-cliquez dessus.
echo.
exit /b 0

:nopython
echo ERREUR : Python introuvable. Installez Python 3.12 depuis https://www.python.org/downloads/
echo          (cochez "Add python.exe to PATH" pendant l'installation), puis relancez build.bat.
exit /b 1
:oldpython
echo ERREUR : Python 3.11 ou plus recent est requis.
exit /b 1
:testfail
echo ERREUR : des tests ont echoue, l'exe n'a pas ete construit.
echo          Relancez avec "build.bat --sans-tests" pour construire quand meme.
exit /b 1
:fail
echo ERREUR : la construction a echoue (voir les messages ci-dessus).
exit /b 1
