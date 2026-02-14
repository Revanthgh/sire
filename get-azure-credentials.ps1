# Helper script to retrieve Azure credentials using Azure CLI
# This script attempts to get the required secrets from Azure Key Vault

Write-Host "Attempting to retrieve credentials from Azure..." -ForegroundColor Cyan
Write-Host ""

# Check if Azure CLI is logged in
Write-Host "Checking Azure CLI login status..." -ForegroundColor Yellow
$loginStatus = az account show 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Not logged in to Azure CLI" -ForegroundColor Red
    Write-Host "   Please run: az login" -ForegroundColor Yellow
    exit 1
}
Write-Host "Logged in to Azure CLI" -ForegroundColor Green
Write-Host ""

# Key Vault name
$keyVaultName = "syk-scr-kv-ops-001"

Write-Host "Attempting to retrieve secrets from Key Vault: $keyVaultName" -ForegroundColor Cyan
Write-Host ""

# Try to get each secret
$secrets = @{
    "SIREAZURESPEECHKEY" = "Azure Speech Key"
    "SIREEMBEDDINGKEY" = "Azure OpenAI Embedding Key"
    "SIRESEARCHAPIKEY" = "Azure AI Search Key"
}

$retrieved = @{}
$failed = @()

foreach ($secretName in $secrets.Keys) {
    Write-Host "  Retrieving $($secrets[$secretName])..." -NoNewline
    $value = az keyvault secret show --name $secretName --vault-name $keyVaultName --query "value" -o tsv 2>&1
    
    if ($LASTEXITCODE -eq 0) {
        $retrieved[$secretName] = $value
        Write-Host " OK" -ForegroundColor Green
    } else {
        $failed += $secretName
        Write-Host " FAILED" -ForegroundColor Red
        if ($value -match "Forbidden") {
            Write-Host "     Error: Access denied (403 Forbidden)" -ForegroundColor Yellow
        }
    }
}

Write-Host ""

if ($failed.Count -eq 0) {
    Write-Host "Successfully retrieved all secrets!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Copy these values into start-with-env.ps1:" -ForegroundColor Cyan
    Write-Host ""
    
    if ($retrieved["SIREAZURESPEECHKEY"]) {
        Write-Host "`$env:AZURE_SPEECH_KEY = `"$($retrieved['SIREAZURESPEECHKEY'])`"" -ForegroundColor Gray
    }
    if ($retrieved["SIREEMBEDDINGKEY"]) {
        Write-Host "`$env:SIREEMBEDDINGKEY = `"$($retrieved['SIREEMBEDDINGKEY'])`"" -ForegroundColor Gray
    }
    if ($retrieved["SIRESEARCHAPIKEY"]) {
        Write-Host "`$env:SIRESEARCHAPIKEY = `"$($retrieved['SIRESEARCHAPIKEY'])`"" -ForegroundColor Gray
    }
} else {
    Write-Host "Failed to retrieve some secrets" -ForegroundColor Red
    Write-Host ""
    Write-Host "Missing access to:" -ForegroundColor Yellow
    foreach ($name in $failed) {
        Write-Host "  - $($secrets[$name]) ($name)" -ForegroundColor Gray
    }
    Write-Host ""
    Write-Host "Solutions:" -ForegroundColor Cyan
    Write-Host "  1. Request Key Vault access from your Azure administrator" -ForegroundColor Gray
    Write-Host "  2. Get these values from Azure Portal:" -ForegroundColor Gray
    Write-Host "     - Azure Speech Key: Portal -> Speech Service -> Keys and Endpoint" -ForegroundColor Gray
    Write-Host "     - Azure OpenAI Key: Portal -> Azure OpenAI -> Keys and Endpoint" -ForegroundColor Gray
    Write-Host "     - Azure Search Key: Portal -> AI Search -> Keys" -ForegroundColor Gray
}

Write-Host ""

# Also try to get App Config values
Write-Host "Retrieving values from Azure App Configuration..." -ForegroundColor Cyan
Write-Host ""

$appConfigName = "syk-scr-azure-appconfig-eastus2-engage-001"

$configs = @{
    "SIRE_EMBEDDING_ENDPOINT" = "Azure OpenAI Endpoint"
    "SIRE_SEARCH_ENDPOINT" = "Azure AI Search Endpoint"
    "SIRE_SPEECH_REGION" = "Azure Speech Region"
}

foreach ($configKey in $configs.Keys) {
    Write-Host "  Retrieving $($configs[$configKey])..." -NoNewline
    $value = az appconfig kv show --name $appConfigName --key $configKey --query "value" -o tsv 2>&1
    
    if ($LASTEXITCODE -eq 0 -and $value) {
        Write-Host " OK: $value" -ForegroundColor Green
    } else {
        Write-Host " Not found" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Done!" -ForegroundColor Green
