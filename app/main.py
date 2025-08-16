from __future__ import annotations

import sys
import os
from pathlib import Path

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ui.main_window import MainWindow


def main() -> None:
    window = MainWindow()
    window.run()


if __name__ == "__main__":
    main()

