$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Run the initial installation in README.md first.' }
& $python local_desk.py --port 8730
exit $LASTEXITCODE
