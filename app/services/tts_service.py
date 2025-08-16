from __future__ import annotations

import asyncio
from pathlib import Path
from typing import AsyncIterator

import edge_tts


class TTSService:
    """Text-to-Speech service using Microsoft Edge Neural voices via edge-tts."""

    def __init__(self) -> None:
        pass

    async def synthesize_to_file(self, *, text: str, voice: str, rate: str, output_path: Path) -> None:
        """Synthesize text to MP3 file.

        Args:
            text: Text content to speak.
            voice: ShortName of the voice, e.g., 'en-US-AriaNeural'.
            rate: Rate string like '+0%', '+10%', '-20%'.
            output_path: Destination .mp3 file path.
        """
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                # We ignore WordBoundary and other events for now

    def synthesize_to_file_blocking(self, *, text: str, voice: str, rate: str, output_path: Path) -> None:
        """Blocking wrapper around the async synthesize method, suitable for threads."""
        asyncio.run(self.synthesize_to_file(text=text, voice=voice, rate=rate, output_path=output_path))


__all__ = ["TTSService"]

