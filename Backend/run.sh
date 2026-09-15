#!/bin/bash
# SIRE Backend launcher - tries dotnet first, falls back to Node.js
if command -v dotnet &> /dev/null; then
    echo "Using .NET backend..."
    dotnet run
else
    echo "dotnet not found, using Node.js backend..."
    node server.js
fi
