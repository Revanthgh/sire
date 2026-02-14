# PowerShell launcher for Python Speech Service
# Usage: .\start.ps1 [websocket|http]

param(
    [Parameter(Position=0)]
    [ValidateSet("websocket", "http", "ws")]
    [string]$Mode = "websocket",
    
    [Parameter()]
    [string]$HubUrl = "",  # Will be fetched from App Config if empty
    
    [Parameter()]
    [int]$Port = 5000
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "╔═══════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║      Python Speech Service Launcher (PowerShell)         ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Python not found in PATH" -ForegroundColor Red
    Write-Host "   Please install Python 3.8 or later" -ForegroundColor Yellow
    exit 1
}

# Check if virtual environment exists and activate it
$VenvPath = Join-Path $ScriptDir "venv"
if (Test-Path (Join-Path $VenvPath "Scripts\Activate.ps1")) {
    Write-Host "🐍 Activating virtual environment..." -ForegroundColor Green
    & (Join-Path $VenvPath "Scripts\Activate.ps1")
}

# Build command
$PythonScript = Join-Path $ScriptDir "start.py"

$Arguments = @("--mode", $Mode)

if ($Mode -eq "websocket" -or $Mode -eq "ws") {
    $Arguments += "--hub-url"
    $Arguments += $HubUrl
} elseif ($Mode -eq "http") {
    $Arguments += "--port"
    $Arguments += $Port
}

Write-Host "🚀 Launching Python Speech Service..." -ForegroundColor Green
Write-Host "   Mode: $Mode" -ForegroundColor Cyan

if ($Mode -eq "websocket" -or $Mode -eq "ws") {
    Write-Host "   Hub URL: $HubUrl" -ForegroundColor Cyan
} else {
    Write-Host "   Port: $Port" -ForegroundColor Cyan
}

Write-Host ""

# Run Python script
& python $PythonScript @Arguments
