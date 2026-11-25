@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Python venv not found at venv\Scripts\python.exe
    pause
    exit /b 1
)

call "venv\Scripts\activate.bat"
if "%NEXORA_CLUSTER_DRYRUN%"=="1" (
    "venv\Scripts\python.exe" -m microservices.cluster_runner --all
    exit /b %ERRORLEVEL%
)

if not "%NEXORA_NO_BROWSER%"=="1" (
    start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:8000/services/home/index.html"
)
"venv\Scripts\python.exe" -m microservices.cluster_runner --all
endlocal
