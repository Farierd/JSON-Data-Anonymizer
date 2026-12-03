@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Kaynnista ensin Kaynnista.bat.
 pause
 exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 goto end
.venv\Scripts\python.exe scripts\run_tests.py
set RESULT=%ERRORLEVEL%
if exist reports\testiraportti.html start "" reports\testiraportti.html
echo Testien paluukoodi: %RESULT%
:end
pause
