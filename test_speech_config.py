"""
Test script to check speech configuration loading
"""
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from my_package.entity_extraction.config_manager import get_config_manager

print("=" * 60)
print("Testing Speech Configuration Loading")
print("=" * 60)

# Show environment variables
print(f"\nEnvironment Variables:")
print(f"  AZURE_APP_CONFIG_CONNECTION_STRING: {'✅ Set' if os.getenv('AZURE_APP_CONFIG_CONNECTION_STRING') else '❌ Not set'}")
print(f"  AZURE_APP_CONFIG_LABEL: {os.getenv('AZURE_APP_CONFIG_LABEL', 'general (default)')}")
print(f"  AZURE_SPEECH_KEY: {'✅ Set' if os.getenv('AZURE_SPEECH_KEY') else '❌ Not set'}")
print(f"  AZURE_SPEECH_REGION: {os.getenv('AZURE_SPEECH_REGION', '❌ Not set')}")

# Initialize config manager
print(f"\n" + "=" * 60)
print("Initializing ConfigManager...")
print("=" * 60)
config_manager = get_config_manager()

# Check configuration sources
print(f"\nConfiguration Sources:")
sources = config_manager.get_all_config_sources()
for source, enabled in sources.items():
    status = "✅ Enabled" if enabled else "❌ Disabled"
    print(f"  {source}: {status}")

# Try to get speech credentials
print(f"\n" + "=" * 60)
print("Fetching Speech Credentials...")
print("=" * 60)

print("\n1. Trying AZURE_SPEECH_KEY...")
speech_key = config_manager.get_config("AZURE_SPEECH_KEY")
if speech_key:
    print(f"   ✅ Found: {speech_key[:10]}...")
else:
    print(f"   ❌ Not found")

print("\n2. Trying AZURE_SPEECH_REGION...")
speech_region = config_manager.get_config("AZURE_SPEECH_REGION")
if speech_region:
    print(f"   ✅ Found: {speech_region}")
else:
    print(f"   ❌ Not found")

# Try direct App Config keys
if config_manager.azure_app_config_enabled:
    print(f"\n" + "=" * 60)
    print("Checking Azure App Config directly...")
    print("=" * 60)
    
    try:
        print(f"\n1. Looking for SIRE_SPEECH_KEY with label '{config_manager.app_config_label}'...")
        config_setting = config_manager.azure_client.get_configuration_setting(
            key="SIRE_SPEECH_KEY",
            label=config_manager.app_config_label
        )
        if config_setting and config_setting.value:
            print(f"   ✅ Found: {config_setting.value[:10]}...")
        else:
            print(f"   ❌ Not found or empty")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
    
    try:
        print(f"\n2. Looking for SIRE_SPEECH_REGION with label '{config_manager.app_config_label}'...")
        config_setting = config_manager.azure_client.get_configuration_setting(
            key="SIRE_SPEECH_REGION",
            label=config_manager.app_config_label
        )
        if config_setting and config_setting.value:
            print(f"   ✅ Found: {config_setting.value}")
        else:
            print(f"   ❌ Not found or empty")
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")

print(f"\n" + "=" * 60)
print("Test Complete")
print("=" * 60)
