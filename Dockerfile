# ============================================================
# Python Speech Service Dockerfile
# ============================================================
# Builds Python service with Azure SDK support
# Features: Speech transcription, entity extraction, slot mapping, SignalR client
# ============================================================

# Use Python 3.11 slim image
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including libssl1.1
# Note: Debian 13 (trixie) requires special handling for older libssl versions
RUN echo "=== Installing system dependencies ===" && \
    apt-get update && apt-get install -y \
    build-essential \
    libssl-dev \
    ca-certificates \
    libasound2 \
    libasound2-dev \
    wget \
    curl \
    && echo "=== Installed base packages ===" && \
    # Download and install libssl1.1 (required by Azure Speech SDK)
    # Azure Speech SDK requires libssl.so.1.1 specifically
    echo "=== Downloading libssl1.1 for Azure Speech SDK ===" && \
    wget http://archive.ubuntu.com/ubuntu/pool/main/o/openssl/libssl1.1_1.1.1f-1ubuntu2_amd64.deb && \
    dpkg -i libssl1.1_1.1.1f-1ubuntu2_amd64.deb || true && \
    # Fix any dependency issues
    apt-get install -f -y && \
    rm libssl1.1_1.1.1f-1ubuntu2_amd64.deb && \
    # Create symbolic links if needed
    echo "=== Creating symbolic links for libssl ===" && \
    ldconfig && \
    # Verify the library is accessible
    if [ -f /usr/lib/x86_64-linux-gnu/libssl.so.1.1 ]; then \
        echo "✅ libssl.so.1.1 found at /usr/lib/x86_64-linux-gnu/libssl.so.1.1"; \
    elif [ -f /lib/x86_64-linux-gnu/libssl.so.1.1 ]; then \
        echo "✅ libssl.so.1.1 found at /lib/x86_64-linux-gnu/libssl.so.1.1"; \
    else \
        echo "⚠️ libssl.so.1.1 not found in expected locations"; \
        echo "Searching for libssl..."; \
        find / -name "libssl.so*" 2>/dev/null || true; \
    fi && \
    # Verify SSL libraries
    echo "=== Verifying SSL libraries ===" && \
    ldconfig -p | grep libssl && \
    echo "=== Verifying ALSA libraries ===" && \
    ldconfig -p | grep libasound && \
    # Clean up
    rm -rf /var/lib/apt/lists/* && \
    echo "=== System dependencies installation complete ==="

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Make startup script executable
RUN chmod +x /app/startup_with_diagnostics.sh

# Expose health check port
EXPOSE 5000

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV FLASK_ENV=production

# ============================================================
# CONFIGURATION & SECRETS (REQUIRED)
# ============================================================
# This service requires the following environment variables in Azure Container App:
#
# 1. AZURE_APP_CONFIG_CONNECTION_STRING (required for App Configuration)
#    - Secret name in Container App: azure-app-config-connection-string
#    - Environment variable references this secret
#
# 2. SECRET ENVIRONMENT VARIABLES (lowercase - reference Key Vault secrets)
#    The following environment variables reference secrets stored in Container App:
#    - sireopenaiapikey           → References Key Vault secret: SIREOPENAIAPIKEY
#    - sireazurespeechkey         → References Key Vault secret: SIREAZURESPEECHKEY
#    - siresignalrconnectionstring → References Key Vault secret: SIRESIGNALRCONNECTIONSTRING
#    - sireembeddingkey           → References Key Vault secret: SIREEMBEDDINGKEY
#    - siresearchapikey           → References Key Vault secret: SIRESEARCHAPIKEY
#    - sirespeechkey              → References Key Vault secret: SIRESPEECHKEY
#
# Azure Portal Configuration Steps:
# 1. Navigate to Container App → Secrets
#    - Create secrets that reference Key Vault (one for each secret above)
#
# 2. Navigate to Containers → Environment variables
#    - Add AZURE_APP_CONFIG_CONNECTION_STRING (reference secret)
#    - Add each lowercase secret name (sireopenaiapikey, etc.) as env vars
#      that reference the corresponding Container App secret
#
# Note: Service now uses environment variables instead of direct Key Vault access
#       to avoid managed identity issues
# ============================================================

# Health check - checks every 30s, waits 40s for startup
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:5000/health || exit 1

# Run the application with diagnostics
CMD ["/bin/bash", "/app/startup_with_diagnostics.sh"]
