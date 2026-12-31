param([int]$OllamaPort=11574, [int]$Port=8730, [switch]$Test)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

if (!(Test-Path $python)) { throw 'Run the installation in README.md first.' }
$env:SALES_OLLAMA_PORT="$OllamaPort"
if ($Test) {
    & $python acceptance.py
} else {
    & $python offline_server.py --port $Port
}
exit $LASTEXITCODE
