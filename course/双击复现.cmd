@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
python -B demo.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Please check Python (tested on 3.10.13) and extract the complete archive.
pause
exit /b 1
