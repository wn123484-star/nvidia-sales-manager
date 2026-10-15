@echo off
setlocal
cd /d "%~dp0"
set "APP_PORT=8002"
if not "%~1"=="" set "APP_PORT=%~1"
title Nvidia - Local server
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" -Port "%APP_PORT%"
set "APP_EXIT=%ERRORLEVEL%"
echo.
pause
exit /b %APP_EXIT%
