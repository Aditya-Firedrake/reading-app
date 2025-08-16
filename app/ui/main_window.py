from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import tempfile
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext

from app.services.voice_service import VoiceService, Voice
from app.services.tts_service import TTSService
from app.services.audio_player import AudioPlayer


@dataclass
class SynthesisRequest:
    text: str
    voice_short_name: str
    rate: str
    output_path: Path


class SynthesisWorker:
    def __init__(self, request: SynthesisRequest, on_finished, on_error) -> None:
        self._request = request
        self._tts = TTSService()
        self._on_finished = on_finished
        self._on_error = on_error

    def run(self) -> None:
        try:
            self._tts.synthesize_to_file_blocking(
                text=self._request.text,
                voice=self._request.voice_short_name,
                rate=self._request.rate,
                output_path=self._request.output_path,
            )
            self._on_finished(self._request.output_path)
        except Exception as exc:  # noqa: BLE001
            self._on_error(str(exc))


class MainWindow:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Smart TTS Assistant")
        self.root.geometry("900x600")
        
        # Services
        self.voice_service = VoiceService()
        self.audio_player = AudioPlayer()

        # Variables
        self.selected_locale = tk.StringVar()
        self.selected_voice = tk.StringVar()
        self.rate_value = tk.IntVar(value=0)
        
        # Temp directory
        self._temp_dir = Path(tempfile.gettempdir()) / "smart_tts_assistant"
        self._temp_dir.mkdir(parents=True, exist_ok=True)

        self._create_widgets()
        self._load_voices()
        self._apply_dark_theme()

    def _create_widgets(self) -> None:
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(3, weight=2)
        main_frame.rowconfigure(4, weight=1)

        # Controls row 1
        ttk.Label(main_frame, text="Language:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.locale_combo = ttk.Combobox(main_frame, textvariable=self.selected_locale, state="readonly")
        self.locale_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Label(main_frame, text="Voice:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.voice_combo = ttk.Combobox(main_frame, textvariable=self.selected_voice, state="readonly")
        self.voice_combo.grid(row=0, column=3, sticky=(tk.W, tk.E))

        # Controls row 2
        self.rate_label = ttk.Label(main_frame, text="Rate: +0%")
        self.rate_label.grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        
        self.rate_slider = ttk.Scale(main_frame, from_=-50, to=50, orient=tk.HORIZONTAL, 
                                   variable=self.rate_value, command=self._on_rate_changed)
        self.rate_slider.grid(row=1, column=1, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))

        # Text area
        ttk.Label(main_frame, text="Text to speak:").grid(row=2, column=0, sticky=tk.W, pady=(10, 5))
        
        # Create text widget with scrollbar
        text_frame = ttk.Frame(main_frame)
        text_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)
        
        self.text_edit = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD, height=15)
        self.text_edit.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E))
        
        self.btn_speak = ttk.Button(button_frame, text="Speak", command=self._on_click_speak)
        self.btn_speak.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_stop = ttk.Button(button_frame, text="Stop", command=self._on_click_stop, state="disabled")
        self.btn_stop.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_clipboard = ttk.Button(button_frame, text="Paste from Clipboard", command=self._on_click_clipboard)
        self.btn_clipboard.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_save = ttk.Button(button_frame, text="Save to MP3", command=self._on_click_save)
        self.btn_save.pack(side=tk.LEFT, padx=(0, 5))
        
        self.btn_clear = ttk.Button(button_frame, text="Clear", command=self._on_click_clear)
        self.btn_clear.pack(side=tk.LEFT)

        # Bind events
        self.locale_combo.bind('<<ComboboxSelected>>', self._on_locale_changed)
        self.voice_combo.bind('<<ComboboxSelected>>', self._on_voice_changed)

    def _apply_dark_theme(self) -> None:
        # Configure dark theme colors
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('TFrame', background='#121212')
        style.configure('TLabel', background='#121212', foreground='#E0E0E0')
        style.configure('TButton', background='#1E1E1E', foreground='#E0E0E0')
        style.configure('TCombobox', background='#1E1E1E', foreground='#E0E0E0')
        style.configure('TScale', background='#121212')
        
        # Configure text widget
        self.text_edit.configure(
            bg='#0B0B0B',
            fg='#E0E0E0',
            insertbackground='#E0E0E0',
            selectbackground='#2A2A2A',
            font=('Consolas', 11)
        )
        
        # Configure root
        self.root.configure(bg='#121212')

    def _load_voices(self) -> None:
        try:
            locales = self.voice_service.list_locales()
            self.locale_combo['values'] = locales
            
            # Select default locale if present
            default_voice = self.voice_service.default_voice()
            if default_voice.locale in locales:
                self.selected_locale.set(default_voice.locale)
                self._populate_voices_for_locale(default_voice.locale)
                # Select default voice
                self.selected_voice.set(default_voice.friendly_name)
            else:
                # Select first locale
                if locales:
                    self.selected_locale.set(locales[0])
                    self._populate_voices_for_locale(locales[0])
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Voice Load Error", f"Failed to load voices: {exc}")

    def _populate_voices_for_locale(self, locale: str) -> None:
        voices = self.voice_service.list_voices(locale)
        voice_names = [v.friendly_name for v in voices]
        self.voice_combo['values'] = voice_names
        if voice_names:
            self.selected_voice.set(voice_names[0])

    def _on_locale_changed(self, event=None) -> None:
        self._populate_voices_for_locale(self.selected_locale.get())

    def _on_voice_changed(self, event=None) -> None:
        # No-op placeholder for future expansion
        pass

    def _on_rate_changed(self, value) -> None:
        rate_str = f"{self.rate_value.get():+d}%"
        self.rate_label.config(text=f"Rate: {rate_str}")

    def _current_rate(self) -> str:
        return f"{self.rate_value.get():+d}%"

    def _get_selected_voice(self) -> Optional[Voice]:
        friendly = self.selected_voice.get()
        if not friendly:
            return None
        voices = self.voice_service.list_voices(self.selected_locale.get())
        for v in voices:
            if v.friendly_name == friendly:
                return v
        return None

    def _on_click_clipboard(self) -> None:
        try:
            clipboard_text = self.root.clipboard_get()
            if clipboard_text:
                self.text_edit.insert(tk.END, clipboard_text)
            else:
                messagebox.showinfo("Clipboard", "Clipboard is empty or contains non-text data.")
        except tk.TclError:
            messagebox.showinfo("Clipboard", "Clipboard is empty or contains non-text data.")

    def _on_click_speak(self) -> None:
        text = self.text_edit.get(1.0, tk.END).strip()
        if not text:
            messagebox.showinfo("Speak", "Please enter some text to speak.")
            return
        voice = self._get_selected_voice()
        if not voice:
            messagebox.showwarning("Speak", "No voice selected.")
            return
        temp_path = self._temp_dir / "current.mp3"
        req = SynthesisRequest(
            text=text,
            voice_short_name=voice.short_name,
            rate=self._current_rate(),
            output_path=temp_path,
        )
        self._start_synthesis(req, autoplay=True)

    def _on_click_stop(self) -> None:
        self.audio_player.stop()
        self.btn_stop.config(state="disabled")
        self.btn_speak.config(state="normal")

    def _on_click_save(self) -> None:
        text = self.text_edit.get(1.0, tk.END).strip()
        if not text:
            messagebox.showinfo("Save MP3", "Please enter some text to save.")
            return
        voice = self._get_selected_voice()
        if not voice:
            messagebox.showwarning("Save MP3", "No voice selected.")
            return
        filename = filedialog.asksaveasfilename(
            defaultextension=".mp3",
            filetypes=[("MP3 Files", "*.mp3"), ("All Files", "*.*")]
        )
        if not filename:
            return
        req = SynthesisRequest(
            text=text,
            voice_short_name=voice.short_name,
            rate=self._current_rate(),
            output_path=Path(filename),
        )
        self._start_synthesis(req, autoplay=False)

    def _on_click_clear(self) -> None:
        self.text_edit.delete(1.0, tk.END)

    def _start_synthesis(self, request: SynthesisRequest, autoplay: bool) -> None:
        self.btn_speak.config(state="disabled")
        self.btn_stop.config(state="disabled")
        
        def on_finished(output_path):
            self.root.after(0, lambda: self._on_synthesis_finished(output_path, autoplay))
        
        def on_error(message):
            self.root.after(0, lambda: self._on_synthesis_error(message))
        
        worker = SynthesisWorker(request, on_finished, on_error)
        thread = threading.Thread(target=worker.run, daemon=True)
        thread.start()

    def _on_synthesis_finished(self, output_path: Path, autoplay: bool) -> None:
        self.btn_speak.config(state="normal")
        if autoplay:
            try:
                self.audio_player.play(output_path)
                self.btn_stop.config(state="normal")
            except Exception as exc:  # noqa: BLE001
                messagebox.showerror("Playback Error", f"Failed to play audio: {exc}")
                self.btn_stop.config(state="disabled")
        else:
            messagebox.showinfo("Saved", f"Audio saved to: {output_path}")

    def _on_synthesis_error(self, message: str) -> None:
        self.btn_speak.config(state="normal")
        self.btn_stop.config(state="disabled")
        messagebox.showerror("Synthesis Error", message)

    def run(self) -> None:
        self.root.mainloop()

