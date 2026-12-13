@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -u stack.py --prepare --evaluate --browser
) else (
  where python3.12.exe >nul 2>nul
  if errorlevel 1 (
    py -3.12 -u stack.py --prepare --evaluate --browser
  ) else (
    python3.12.exe -u stack.py --prepare --evaluate --browser
  )
)
set "lab_result=%errorlevel%"
if not "%lab_result%"=="0" echo No se completo la validacion. Revisa el ultimo paso.
pause
exit /b %lab_result%
