@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python experiment.py
) else (
  py -3 experiment.py
)
pause
