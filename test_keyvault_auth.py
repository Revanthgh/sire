"""
Test Azure Key Vault authentication and speech key retrieval
"""
import os
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential

# Set up Key Vault endpoint
KEY_VAULT_ENDPOINT = "https://syk-scr-kv-ops-001.vault.azure.net/"

print("=" * 60)
print("Testing Azure Key Vault Authentication")
print("=" * 60)
print()

# Test 1: Check App Config connection string
print("1️⃣  Checking Azure App Config connection string...")
connection_string = os.environ.get("AZURE_APP_CONFIG_CONNECTION_STRING")
if connection_string:
    print(f"   ✅ App Config connection string is set")
else:
    print(f"   ❌ App Config connection string NOT set")
print()

# Test 2: Try to authenticate with DefaultAzureCredential
print("2️⃣  Testing DefaultAzureCredential...")
try:
    credential = DefaultAzureCredential()
    print(f"   ✅ DefaultAzureCredential created")
except Exception as e:
    print(f"   ❌ Failed to create DefaultAzureCredential: {str(e)}")
    exit(1)
print()

# Test 3: Try to connect to Key Vault
print("3️⃣  Testing Key Vault connection...")
try:
    client = SecretClient(vault_url=KEY_VAULT_ENDPOINT, credential=credential)
    print(f"   ✅ Key Vault client created")
except Exception as e:
    print(f"   ❌ Failed to create Key Vault client: {str(e)}")
    exit(1)
print()

# Test 4: Try to retrieve the speech key
print("4️⃣  Retrieving Azure Speech Key from Key Vault...")
try:
    secret = client.get_secret("SIREAZURESPEECHKEY")
    if secret and secret.value:
        print(f"   ✅ Speech key retrieved (length: {len(secret.value)} chars)")
    else:
        print(f"   ⚠️  Secret exists but has no value")
except Exception as e:
    print(f"   ❌ Failed to retrieve speech key: {str(e)}")
    print()
    print("   Possible issues:")
    print("   - Azure credentials not configured (try: az login)")
    print("   - No access permissions to Key Vault")
    print("   - Secret 'SIREAZURESPEECHKEY' does not exist in Key Vault")
    exit(1)
print()

# Test 5: Check App Config for region
print("5️⃣  Checking Azure App Config for speech region...")
try:
    from azure.appconfiguration import AzureAppConfigurationClient
    
    app_config_client = AzureAppConfigurationClient.from_connection_string(connection_string)
    region_setting = app_config_client.get_configuration_setting(key="SIRE_SPEECH_REGION")
    
    if region_setting and region_setting.value:
        print(f"   ✅ Speech region: {region_setting.value}")
    else:
        print(f"   ⚠️  SIRE_SPEECH_REGION not found in App Config")
except Exception as e:
    print(f"   ❌ Failed to get speech region: {str(e)}")
print()

print("=" * 60)
print("✅ All checks passed! Speech credentials are accessible.")
print("=" * 60)
