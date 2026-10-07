@echo off
setlocal
cd /d "%~dp0"
set "APP_PORT=8002"
if not "%~1"=="" set "APP_PORT=%~1"
title Nvidia - Share test website
if defined WT_SESSION goto console
where wt.exe >nul 2>nul
if errorlevel 1 goto console
wt.exe -w new new-tab --title "Nvidia - Tunnel" --startingDirectory "%~dp0." powershell.exe -NoProfile -NoExit -ExecutionPolicy Bypass -File "%~dp0tunel.ps1" -Port "%APP_PORT%"
if not errorlevel 1 exit /b 0
:console
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0tunel.ps1" -Port "%APP_PORT%"
set "APP_EXIT=%ERRORLEVEL%"
echo.
pause
exit /b %APP_EXIT%
