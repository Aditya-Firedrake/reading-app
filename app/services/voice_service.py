from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple
import asyncio

import edge_tts


@dataclass(frozen=True)
class Voice:
    short_name: str
    locale: str
    gender: str
    friendly_name: str


class VoiceService:
    """Service to retrieve and cache available Microsoft Edge Neural TTS voices."""

    def __init__(self) -> None:
        self._voices_cache: List[Voice] | None = None
        self._locales_cache: List[str] | None = None

    def list_locales(self) -> List[str]:
        """Return a sorted list of locales like 'en-US', 'fr-FR'."""
        self._ensure_cache()
        assert self._voices_cache is not None
        locales = sorted({v.locale for v in self._voices_cache})
        return locales

    def list_voices(self, locale: str | None = None) -> List[Voice]:
        """Return a list of voices. If locale is provided, filter to that locale."""
        self._ensure_cache()
        assert self._voices_cache is not None
        if locale:
            return [v for v in self._voices_cache if v.locale.lower() == locale.lower()]
        return list(self._voices_cache)

    def default_voice(self, preferred_locale: str = "en-US") -> Voice:
        """Pick a reasonable default voice, preferring a given locale if available."""
        voices = self.list_voices(preferred_locale)
        if voices:
            # Prefer "Aria" style voices if present
            for v in voices:
                if "Aria" in v.friendly_name or "Jenny" in v.friendly_name:
                    return v
            return voices[0]
        # Fallback to any voice
        all_voices = self.list_voices()
        if not all_voices:
            raise RuntimeError("No voices available from edge-tts.")
        return all_voices[0]

    # Internal helpers
    def _ensure_cache(self) -> None:
        if self._voices_cache is not None:
            return
        # Fetch voices synchronously by running the async function
        voices_raw = asyncio.run(edge_tts.list_voices())
        parsed: List[Voice] = []
        for item in voices_raw:
            # Sample keys: "ShortName", "Locale", "Gender", "FriendlyName"
            parsed.append(
                Voice(
                    short_name=item.get("ShortName") or item.get("Name", ""),
                    locale=item.get("Locale", ""),
                    gender=item.get("Gender", ""),
                    friendly_name=item.get("FriendlyName", item.get("ShortName", "")),
                )
            )
        self._voices_cache = parsed
        self._locales_cache = sorted({v.locale for v in parsed})


__all__ = ["Voice", "VoiceService"]

