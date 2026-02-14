"""
Entry point shim - imports main() from the speech_transcription package.
This file exists so that start.py can do: from main import main
"""

from my_package.speech_transcription.main import main

__all__ = ["main"]
