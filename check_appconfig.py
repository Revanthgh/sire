"""
Quick script to check what's in Azure App Configuration
"""
import os
from azure.appconfiguration import AzureAppConfigurationClient

connection_string = os.environ.get("AZURE_APP_CONFIG_CONNECTION_STRING")
if not connection_string:
    print("❌ AZURE_APP_CONFIG_CONNECTION_STRING not set")
    exit(1)

print("✅ Connecting to Azure App Configuration...")
client = AzureAppConfigurationClient.from_connection_string(connection_string)

print("\n📋 Configuration Settings:")
print("-" * 60)

# List all configuration settings
for setting in client.list_configuration_settings():
    print(f"Key: {setting.key}")
    if "KEY" in setting.key.upper() or "SECRET" in setting.key.upper():
        print(f"  Value: ***REDACTED***")
    else:
        print(f"  Value: {setting.value}")
    if setting.label:
        print(f"  Label: {setting.label}")
    print()
