@echo off
setlocal EnableExtensions
title Nexora Mall - Auto Venv Launcher and Web Server
cd /d "%~dp0"

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

echo ============================================================================
echo   NEXORA MALL (V19.6 FINNAL) - AUTO VENV LAUNCHER ^& WEB SERVER
echo ============================================================================
echo.

set "PROJECT_DIR=%~dp0"
set "VENV_DIR=%PROJECT_DIR%venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_ACTIVATE=%VENV_DIR%\Scripts\activate.bat"
if "%PORT%"=="" set "PORT=8000"
set "TARGET_URL=http://127.0.0.1:%PORT%/services/home/index.html"

if exist "%VENV_PY%" goto :VENV_READY

echo [1/4] Khong tim thay venv. Dang tu dong tao moi truong ao venv...
where python >nul 2>&1
if errorlevel 1 goto :NO_PYTHON
python -m venv "%VENV_DIR%"
if errorlevel 1 goto :VENV_FAIL
echo [2/4] Dang cai dat thu vien tu requirements.txt...
"%VENV_PY%" -m pip install --upgrade pip >nul 2>&1
if exist "%PROJECT_DIR%requirements.txt" "%VENV_PY%" -m pip install -r "%PROJECT_DIR%requirements.txt"
if errorlevel 1 goto :PIP_FAIL
goto :VENV_READY

:VENV_READY
echo [1/4] Da san sang moi truong ao venv: "%VENV_DIR%"
if exist "%VENV_ACTIVATE%" call "%VENV_ACTIVATE%"
echo [2/4] Da kich hoat venv thanh cong.
"%VENV_PY%" --version
echo.
echo [3/4] Cac cong truy cap he thong Nexora Mall:
echo   - Trang chu Web Mall  : http://127.0.0.1:%PORT%/services/home/index.html
echo   - Mobile Web App      : http://127.0.0.1:%PORT%/services/mobile/mobile-app.html
echo   - Kenh Nguoi Ban      : http://127.0.0.1:%PORT%/services/seller/seller-dashboard.html
echo   - Tram Shipper 4 Cap  : http://127.0.0.1:%PORT%/services/order_tracking/shipper.html
echo   - Trung Tam Admin     : http://127.0.0.1:%PORT%/services/admin_dispute/admin-center.html
echo.

if "%NEXORA_BAT_DRYRUN%"=="1" goto :DRYRUN_OK

echo [4/4] Dang khoi chay Flask Server (app.py) ^& tu dong mo trinh duyet...
echo       (Giu cua so nay mo khi su dung web. Bam Ctrl+C de tat may chu.)
echo.

if not "%NEXORA_NO_BROWSER%"=="1" start "" /B powershell -NoProfile -WindowStyle Hidden -Command "$u='http://127.0.0.1:%PORT%/services/home/index.html'; for($i=0;$i -lt 40;$i++){ try{ $r=Invoke-WebRequest -Uri 'http://127.0.0.1:%PORT%/api/finance/public-robinhood-summary' -UseBasicParsing -TimeoutSec 2; if($r.StatusCode -eq 200){ Start-Process $u; break } }catch{}; Start-Sleep -Milliseconds 500 }"

"%VENV_PY%" "%PROJECT_DIR%app.py"
set "EXIT_CODE=%ERRORLEVEL%"
echo.
echo [THONG BAO] May chu Flask da dung (Exit code: %EXIT_CODE%).
pause
endlocal
exit /b %EXIT_CODE%

:DRYRUN_OK
echo [DRYRUN OK] Kiem tra cu phap .bat ^& kich hoat venv thanh cong 100%%!
endlocal
exit /b 0

:NO_PYTHON
echo [LOI] Khong tim thay Python trong PATH! Vui long cai dat Python 3.10+ truoc.
pause
endlocal
exit /b 1

:VENV_FAIL
echo [LOI] Khong the tao moi truong ao venv!
pause
endlocal
exit /b 1

:PIP_FAIL
echo [LOI] Cai dat requirements.txt that bai!
pause
endlocal
exit /b 1
