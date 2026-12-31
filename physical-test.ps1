param([switch]$Check)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Install the Python environment from README.md first.' }
if ($Check) { & $python physical_test.py --check; exit $LASTEXITCODE }
$env:SALES_OLLAMA_PORT='11574'
$models=Invoke-RestMethod 'http://127.0.0.1:11574/api/tags'
if ($models.models.name -notcontains 'qwen2.5:1.5b') { throw 'Install qwen2.5:1.5b before disconnecting.' }
& $python physical_test.py
exit $LASTEXITCODE
