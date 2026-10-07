param([ValidateRange(1024, 65535)][int]$Port = 8002)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
try { $taskServer = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/api/me" -UseBasicParsing -TimeoutSec 5 }
catch { throw "Server is not reachable on port $Port. Open server.bat first." }
if ($taskServer.Headers['X-App-Version'] -ne 'auth-tunnel-11') {
    throw 'The running server is an older version. Stop it, then open server.bat again before sharing.'
}
$taskCloudflared = Get-Command cloudflared -ErrorAction SilentlyContinue
if ($taskCloudflared) { $taskTunnelExe = $taskCloudflared.Source }
elseif (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'cloudflared.exe')) { $taskTunnelExe = Join-Path $PSScriptRoot 'cloudflared.exe' }
elseif (Test-Path -LiteralPath "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe") { $taskTunnelExe = "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe" }
else {
    Write-Host 'cloudflared is not installed. Install it with:'
    Write-Host 'winget install --id Cloudflare.cloudflared --exact'
    throw 'Install cloudflared, then reopen tunel.bat.'
}
Write-Host 'Waiting for the share link. It will be highlighted and copied to your clipboard automatically.'
Write-Host 'Keep BOTH the server and tunnel windows open. Press Ctrl+C here to stop sharing.'
Write-Host 'Anyone with the link can test the website. Each new tunnel gets a new link.'
$taskLinkShown = $false
$taskPreviousPreference = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
try {
    & $taskTunnelExe tunnel --url "http://127.0.0.1:$Port" --protocol http2 2>&1 | ForEach-Object {
        $taskLine = $_.ToString()
        Write-Host $taskLine
        $taskMatch = [regex]::Match($taskLine, 'https://(?!api\.|www\.)[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com\b')
        if ($taskMatch.Success -and -not $taskLinkShown) {
            $taskLinkShown = $true
            $taskShareLink = $taskMatch.Value
            Write-Host ''
            Write-Host '============================================================' -ForegroundColor Green
            Write-Host "SHARE LINK: $taskShareLink" -ForegroundColor Cyan
            Write-Host $taskShareLink -ForegroundColor Cyan
            Write-Host 'Windows Terminal: hold Ctrl and click the link to open it.'
            try {
                Set-Clipboard -Value $taskShareLink -ErrorAction Stop
                Write-Host 'Link copied! Use Ctrl+V to send it to your friends.' -ForegroundColor Green
            }
            catch { Write-Host 'Could not copy the link. Select and copy the URL above.' -ForegroundColor Yellow }
            Write-Host '============================================================' -ForegroundColor Green
            Write-Host ''
        }
    }
    $taskTunnelExit = $LASTEXITCODE
}
finally { $ErrorActionPreference = $taskPreviousPreference }
if (-not $taskLinkShown) { Write-Host 'No share link was generated. Check the cloudflared messages above.' -ForegroundColor Yellow }
exit $taskTunnelExit
