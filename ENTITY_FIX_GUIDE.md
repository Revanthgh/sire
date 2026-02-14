# Fixing Entity Generation in POC2 Mode

## Problem Summary
Entities are not being generated because the Python Speech Service's Intent/NER Processor cannot initialize due to missing Azure credentials.

## Root Cause
The service tries to load configuration from:
1. **Azure Key Vault** (requires permissions - currently getting 403 Forbidden)
2. **Azure App Configuration** (some values might be missing)

Your Azure CLI credentials don't have permission to access the Key Vault secrets.

## Solution

I've updated the code to support environment variable fallbacks. Now you can run the service locally by providing the required values as environment variables.

### Steps to Fix

#### Option 1: Use the Quick Start Script (Recommended)

1. **Get the required values from Azure Portal:**

   - **Azure Speech Service:**
     - Go to: Azure Portal → Your Speech Service → Keys and Endpoint
     - Copy: Key 1 and Region

   - **Azure OpenAI:**
     - Go to: Azure Portal → Your Azure OpenAI resource → Keys and Endpoint
     - Copy: Endpoint URL and Key 1

   - **Azure AI Search:**
     - Go to: Azure Portal → Your AI Search resource → Keys
     - Copy: URL and Primary admin key

2. **Edit the start script:**
   - Open: `PythonSpeechService/start-with-env.ps1`
   - Replace all `YOUR_*_HERE` placeholders with actual values from step 1
   - Save the file

3. **Run the script:**
   ```powershell
   cd PythonSpeechService
   .\start-with-env.ps1
   ```

#### Option 2: Manual Environment Variables

Set these environment variables in PowerShell:

```powershell
# Azure Speech Service
$env:AZURE_SPEECH_KEY = "your-speech-key"
$env:AZURE_SPEECH_REGION = "eastus2"

# Azure OpenAI
$env:SIRE_EMBEDDING_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:SIREEMBEDDINGKEY = "your-openai-key"
$env:SIRE_EMBEDDING_VERSION = "2024-02-15-preview"
$env:SIRE_EMBEDDING_DEPLOYMENT = "text-embedding-3-large"

# Azure AI Search
$env:SIRE_SEARCH_ENDPOINT = "https://your-search.search.windows.net"
$env:SIRESEARCHAPIKEY = "your-search-key"
$env:SIRE_INTENT_SLOT_MAPPING = "sire_intent_slot_mapping"

# Azure App Configuration (already set)
$env:AZURE_APP_CONFIG_CONNECTION_STRING = "Endpoint=https://syk-scr-azure-appconfig-eastus2-engage-001.azconfig.io;Id=Yb4w;Secret=8kGvjrDhHLmFQwIoEc06tPSIhqBz8iGd7lUuMBkHKBbLbKtLdNT3JQQJ99BLACHYHv6pmvKfAAACAZAC4FLo"

# Start the service
cd PythonSpeechService
python start.py --mode websocket
```

#### Option 3: Request Key Vault Access (Long-term solution)

Ask your Azure administrator to grant you the following permissions on the Key Vault:
- **Role**: Key Vault Secrets User
- **Scope**: syk-scr-kv-ops-001

Once granted, the service will automatically load secrets from Key Vault.

## What Changed

I made the following improvements:

1. **Enhanced Error Messages:**
   - The service now shows exactly which configurations are missing
   - Displays detailed diagnostics during initialization

2. **Environment Variable Fallbacks:**
   - The Intent/NER config now checks environment variables before Key Vault
   - This allows local development without Key Vault access

3. **Better Configuration Visibility:**
   - Shows which values are loaded (SET vs NOT SET)
   - Displays error details including missing configurations

## Expected Output After Fix

When you run the service with correct environment variables, you should see:

```
📋 Loading Intent NER POC-2 configuration...
   Loading from Azure App Configuration...
   Loading from Azure Key Vault...
✅ Configuration loaded successfully
   Search Endpoint: ✅ SET
   Search API Key: ✅ SET
   OpenAI Endpoint: ✅ SET
   OpenAI API Key: ✅ SET
   Intent Index: sire_intent_slot_mapping
   Embedding Deployment: text-embedding-3-large
✅ Intent/NER Processor initialized (POC2 - Azure Search)
```

Then when you speak in POC2 mode, entities will be extracted and displayed in the UI.

## Files Modified

1. `PythonSpeechService/src/main.py` - Enhanced error messages
2. `PythonSpeechService/src/my_package/intent_ner_poc2/config.py` - Added environment variable fallbacks
3. `PythonSpeechService/start-with-env.ps1` - Created quick start script

## Next Steps

1. Fill in the values in `start-with-env.ps1`
2. Run the script
3. Test POC2 mode in the UI
4. Verify entities appear in the UI
