#!/usr/bin/env python3
"""
Smart TTS Assistant - Launcher Script
"""

import sys
import os
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent / "app"
sys.path.insert(0, str(app_dir))

if __name__ == "__main__":
    from main import main
    main()
