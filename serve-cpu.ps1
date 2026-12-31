# Keep this terminal open. Only this new Ollama process uses these settings.
param([int]$Port=11574)
$ErrorActionPreference='Stop'
$env:OLLAMA_HOST="127.0.0.1:$Port"
$env:OLLAMA_NO_CLOUD='1'
$env:CUDA_VISIBLE_DEVICES='-1'
$env:OLLAMA_VULKAN='0'
ollama serve
