@echo off
chcp 65001 >nul
title Nexora Mall — Auto Venv Launcher & Web Server
cd /d "%~dp0"

echo ============================================================================
echo   NEXORA MALL (V19.5 FINNAL) - KHOI DONG MOI TRUONG VENV ^& WEB SERVER
echo ============================================================================
echo.

set "VENV_DIR=%~dp0venv"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
set "VENV_ACTIVATE=%VENV_DIR%\Scripts\activate.bat"
set "PORT=8000"
set "TARGET_URL=http://127.0.0.1:%PORT%/services/home/index.html"

if not exist "%VENV_PY%" (
    echo [1/4] Khong tim thay thu muc venv. Dang tao moi venv tu dong...
    where python >nul 2>&1
    if errorlevel 1 (
        echo [LOI] Khong tim thay Python trong PATH! Vui long cai dat Python 3.10+ truoc.
        pause
        exit /b 1
    )
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [LOI] Tao venv that bai!
        pause
        exit /b 1
    )
    echo [2/4] Dang cai dat thu vien tu requirements.txt trong venv...
    "%VENV_PY%" -m pip install --upgrade pip >nul 2>&1
    if exist "%~dp0requirements.txt" (
        "%VENV_PY%" -m pip install -r "%~dp0requirements.txt"
    )
) else (
    echo [1/4] Da phat hien moi truong ao venv tai: %VENV_DIR%
)

if exist "%VENV_ACTIVATE%" (
    echo [2/4] Dang kich hoat venv (activate.bat)...
    call "%VENV_ACTIVATE%"
)

echo [3/4] Kiem tra cac cong truy cap he thong Nexora Mall:
echo   - Trang chu Web Mall  : http://127.0.0.1:%PORT%/services/home/index.html
echo   - Mobile Web App      : http://127.0.0.1:%PORT%/services/mobile/mobile-app.html
echo   - Kenh Nguoi Ban      : http://127.0.0.1:%PORT%/services/seller/seller-dashboard.html
echo   - Tram Shipper 4 Cap  : http://127.0.0.1:%PORT%/services/order_tracking/shipper.html
echo   - Trung Tam Admin     : http://127.0.0.1:%PORT%/services/admin_dispute/admin-center.html
echo.
echo [4/4] Dang khoi chay Flask Server (app.py) ^& tu dong mo trinh duyet...

start "" /B powershell -NoProfile -Command "$u='%TARGET_URL%'; for($i=0;$i -lt 35;$i++){ try{ $r=Invoke-WebRequest -Uri 'http://127.0.0.1:%PORT%/api/home/products?limit=1' -UseBasicParsing -TimeoutSec 2; if($r.StatusCode -eq 200){ Start-Process $u; break } }catch{}; Start-Sleep -Milliseconds 500 }"

"%VENV_PY%" "%~dp0app.py"

if errorlevel 1 (
    echo.
    echo [CANH BAO] May chu da dung voi ma loi %ERRORLEVEL%.
    pause
)
endlocal
