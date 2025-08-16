from __future__ import annotations

from pathlib import Path
from typing import Optional
import pygame


class AudioPlayer:
    """Simple MP3 player built on top of pygame.mixer."""

    def __init__(self) -> None:
        self._initialized: bool = False
        self._current_path: Optional[Path] = None

    def _ensure_init(self) -> None:
        if self._initialized:
            return
        pygame.mixer.init()
        self._initialized = True

    def play(self, file_path: Path) -> None:
        self._ensure_init()
        self.stop()
        self._current_path = file_path
        pygame.mixer.music.load(str(file_path))
        pygame.mixer.music.play()

    def stop(self) -> None:
        if not self._initialized:
            return
        pygame.mixer.music.stop()
        self._current_path = None

    def is_playing(self) -> bool:
        if not self._initialized:
            return False
        return pygame.mixer.music.get_busy()


__all__ = ["AudioPlayer"]

