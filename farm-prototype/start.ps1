param([int]$Port = 8016)
$ErrorActionPreference = 'Stop'
$farmPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (-not (Test-Path -LiteralPath $farmPython)) {
    $farmCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $farmCommand) { throw 'Cần Python 3.10 trở lên để chạy demo.' }
    $farmPython = $farmCommand.Source
}
Write-Host "Mở http://127.0.0.1:$Port để chơi. Nhấn Ctrl+C để dừng." -ForegroundColor Green
& $farmPython (Join-Path $PSScriptRoot 'server.py') --port $Port
