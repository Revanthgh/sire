# Quick Start Script for Python Speech Service
# This script sets required environment variables and starts the service

# =============================================================================
# REQUIRED: Fill in these values from Azure Portal
# =============================================================================

# Azure Speech Service (get from Azure Portal -> Speech Service -> Keys and Endpoint)
$env:AZURE_SPEECH_KEY = "YOUR_SPEECH_KEY_HERE"
$env:AZURE_SPEECH_REGION = "eastus2"

# Azure OpenAI (get from Azure Portal -> Azure OpenAI -> Keys and Endpoint)
$env:SIRE_EMBEDDING_ENDPOINT = "YOUR_OPENAI_ENDPOINT_HERE"  # e.g., https://your-resource.openai.azure.com/
$env:SIREEMBEDDINGKEY = "YOUR_OPENAI_KEY_HERE"
$env:SIRE_EMBEDDING_VERSION = "2024-02-15-preview"
$env:SIRE_EMBEDDING_DEPLOYMENT = "text-embedding-3-large"

# Azure AI Search (get from Azure Portal -> AI Search -> Keys)
$env:SIRE_SEARCH_ENDPOINT = "YOUR_SEARCH_ENDPOINT_HERE"  # e.g., https://your-search.search.windows.net
$env:SIRESEARCHAPIKEY = "YOUR_SEARCH_API_KEY_HERE"
$env:SIRE_INTENT_SLOT_MAPPING = "sire_intent_slot_mapping"

# Azure App Configuration (already provided)
$env:AZURE_APP_CONFIG_CONNECTION_STRING = "Endpoint=https://syk-scr-azure-appconfig-eastus2-engage-001.azconfig.io;Id=Yb4w;Secret=8kGvjrDhHLmFQwIoEc06tPSIhqBz8iGd7lUuMBkHKBbLbKtLdNT3JQQJ99BLACHYHv6pmvKfAAACAZAC4FLo"

# =============================================================================
# Validation
# =============================================================================

Write-Host "🔍 Validating configuration..." -ForegroundColor Cyan

$missingVars = @()

if ($env:AZURE_SPEECH_KEY -eq "YOUR_SPEECH_KEY_HERE") { $missingVars += "AZURE_SPEECH_KEY" }
if ($env:SIRE_EMBEDDING_ENDPOINT -eq "YOUR_OPENAI_ENDPOINT_HERE") { $missingVars += "SIRE_EMBEDDING_ENDPOINT" }
if ($env:SIREEMBEDDINGKEY -eq "YOUR_OPENAI_KEY_HERE") { $missingVars += "SIREEMBEDDINGKEY" }
if ($env:SIRE_SEARCH_ENDPOINT -eq "YOUR_SEARCH_ENDPOINT_HERE") { $missingVars += "SIRE_SEARCH_ENDPOINT" }
if ($env:SIRESEARCHAPIKEY -eq "YOUR_SEARCH_API_KEY_HERE") { $missingVars += "SIRESEARCHAPIKEY" }

if ($missingVars.Count -gt 0) {
    Write-Host ""
    Write-Host "❌ Missing required values:" -ForegroundColor Red
    foreach ($var in $missingVars) {
        Write-Host "   - $var" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host "Please fill in the required values in this script before running." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To get these values from Azure Portal:" -ForegroundColor Cyan
    Write-Host "  1. AZURE_SPEECH_KEY: Azure Portal -> Speech Service -> Keys and Endpoint" -ForegroundColor Gray
    Write-Host "  2. SIRE_EMBEDDING_ENDPOINT & KEY: Azure Portal -> Azure OpenAI -> Keys and Endpoint" -ForegroundColor Gray
    Write-Host "  3. SIRE_SEARCH_ENDPOINT & KEY: Azure Portal -> AI Search -> Keys" -ForegroundColor Gray
    Write-Host ""
    exit 1
}

# =============================================================================
# Start Service
# =============================================================================

Write-Host "✅ All required values are set" -ForegroundColor Green
Write-Host ""
Write-Host "🚀 Starting Python Speech Service..." -ForegroundColor Cyan
Write-Host ""

# Change to PythonSpeechService directory and start
Set-Location -Path $PSScriptRoot
python start.py --mode websocket
