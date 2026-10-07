param([ValidateRange(1024, 65535)][int]$Port = 8002)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:PORT = [string]$Port
$taskExistingResponse = $null
try { $taskExistingResponse = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/me" -UseBasicParsing -TimeoutSec 3 }
catch { }
if ($taskExistingResponse) {
    if ($taskExistingResponse.Headers['X-App-Version'] -eq 'auth-tunnel-11') {
        Write-Host "Server is already running: http://localhost:$Port"
        exit 0
    }
    throw "Port $Port is used by an older server. Stop that server first, or run server.bat with another port."
}
Write-Host "Website: http://localhost:$Port"
Write-Host 'Keep this window open. Press Ctrl+C to stop the server.'
$taskPython = Get-Command python -ErrorAction SilentlyContinue
$taskPythonLauncher = Get-Command py -ErrorAction SilentlyContinue
$taskCandidates = @()
if ($taskPython) { $taskCandidates += @{Exe=$taskPython.Source; Prefix=@()} }
if ($taskPythonLauncher) { $taskCandidates += @{Exe=$taskPythonLauncher.Source; Prefix=@('-3')} }
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if (Test-Path -LiteralPath $bundledPython) { $taskCandidates += @{Exe=$bundledPython; Prefix=@()} }
$taskSelected = $null
foreach ($taskCandidate in $taskCandidates) {
    $taskPrefix = $taskCandidate.Prefix
    try {
        & $taskCandidate.Exe @taskPrefix -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' *> $null
        if ($LASTEXITCODE -eq 0) { $taskSelected = $taskCandidate; break }
    }
    catch { }
}
if (-not $taskSelected) { throw 'Install Python 3.10 or newer, then reopen server.bat.' }
$taskPrefix = $taskSelected.Prefix
& $taskSelected.Exe @taskPrefix app.py
exit $LASTEXITCODE
