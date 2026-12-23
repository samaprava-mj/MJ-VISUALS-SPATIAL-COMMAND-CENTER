$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $project ".venv\Scripts\python.exe"
$logs = Join-Path $project "logs"

New-Item -ItemType Directory -Force -Path $logs | Out-Null
Add-Content "$logs\launcher.log" "$(Get-Date) - Starting MJ Visuals."

& $python -u (Join-Path $project "app.py") >> "$logs\server.log" 2>> "$logs\server-error.log"

$code = $LASTEXITCODE
Add-Content "$logs\launcher.log" "$(Get-Date) - Server exited with code $code."
exit $code
