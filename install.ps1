$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

Write-Host "=== Local Interview Assistant setup ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found. Install Python 3.13 (64-bit) and enable 'Add Python to PATH'."
}

$version = python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "Python: $version"

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Package installation failed. Check the message above and try again." }

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host ""
    Write-Host "Ollama is not installed yet." -ForegroundColor Yellow
    Write-Host "Install Ollama for Windows, then use the model named in config.json."
    Write-Host ""
} else {
    $configuredModel = (Get-Content -LiteralPath "config.json" -Raw | ConvertFrom-Json).ollama_model
    Write-Host "Configured model: $configuredModel"
    Write-Host "Check 'ollama list' to confirm it is installed. Setup does not download models."
}

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "1. Edit the files in .\context\"
Write-Host "2. Run .\run.ps1"
