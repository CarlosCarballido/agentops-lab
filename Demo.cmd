@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" replay.py --open
) else (
  where python3.12.exe >nul 2>nul
  if errorlevel 1 (
    py -3.12 replay.py --open
  ) else (
    python3.12.exe replay.py --open
  )
)
if errorlevel 1 pause
