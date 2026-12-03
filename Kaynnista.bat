@echo off
setlocal
cd /d "%~dp0" || goto error
if not exist "app.py" goto missing
if not exist "requirements.txt" goto missing
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys" >nul 2>&1
    if not errorlevel 1 goto dependencies
    echo Virtuaaliymparisto ei toimi. Nimea .venv-kansio uudelleen ja yrita uudestaan.
    goto error
)
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    py -3 -m venv .venv
    if errorlevel 1 goto error
    goto dependencies
)
python -c "import sys" >nul 2>&1
if errorlevel 1 (
    echo Pythonia ei loydy. Asenna Python ja yrita uudelleen.
    goto error
)
python -m venv .venv
if errorlevel 1 goto error
:dependencies
".venv\Scripts\python.exe" -c "import openpyxl, defusedxml" >nul 2>&1
if errorlevel 1 (
    echo Asennetaan tarvittavat kirjastot...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto error
)
echo Kaynnistetaan DataMask...
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto error
pause
exit /b 0
:missing
echo Pura koko ZIP-paketti. app.py tai requirements.txt puuttuu.
:error
echo Kaynnistys epaonnistui. Tarkista ylla oleva ilmoitus.
pause
exit /b 1
