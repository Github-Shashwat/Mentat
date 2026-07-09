$ErrorActionPreference = "Stop"

Set-Location (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path ".venv")) {
  $python = "python"
  if (Get-Command py -ErrorAction SilentlyContinue) {
    py -3.12 --version *> $null
    if ($LASTEXITCODE -eq 0) {
      $python = "py -3.12"
    }
  }
  Invoke-Expression "$python -m venv .venv"
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

Push-Location frontend
npm install
Pop-Location

Write-Host "Sentinel AI setup complete."
