from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path
from typing import Dict, Any
import json

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request, jsonify, send_file, Response
from werkzeug.utils import secure_filename

from app.services.voice_service import VoiceService, Voice
from app.services.tts_service import TTSService


app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Services
voice_service = VoiceService()
tts_service = TTSService()

# Temp directory for audio files
temp_dir = Path(tempfile.gettempdir()) / "smart_tts_web"
temp_dir.mkdir(parents=True, exist_ok=True)


@app.route('/')
def index():
    """Main page with the TTS interface."""
    try:
        locales = voice_service.list_locales()
        default_voice = voice_service.default_voice()
        voices = voice_service.list_voices(default_voice.locale)
        
        return render_template('index.html', 
                             locales=locales,
                             voices=voices,
                             default_locale=default_voice.locale,
                             default_voice=default_voice.friendly_name)
    except Exception as e:
        return f"Error loading voices: {str(e)}", 500


@app.route('/api/voices/<locale>')
def get_voices(locale):
    """API endpoint to get voices for a specific locale."""
    try:
        voices = voice_service.list_voices(locale)
        return jsonify([{
            'short_name': v.short_name,
            'friendly_name': v.friendly_name,
            'gender': v.gender
        } for v in voices])
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/synthesize', methods=['POST'])
def synthesize():
    """API endpoint to synthesize text to speech."""
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        voice_name = data.get('voice', '')
        rate = data.get('rate', '+0%')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        if not voice_name:
            return jsonify({'error': 'No voice selected'}), 400
        
        # Find the voice by friendly name
        voice = None
        for locale in voice_service.list_locales():
            voices = voice_service.list_voices(locale)
            for v in voices:
                if v.friendly_name == voice_name:
                    voice = v
                    break
            if voice:
                break
        
        if not voice:
            return jsonify({'error': 'Voice not found'}), 400
        
        # Generate unique filename
        import uuid
        filename = f"tts_{uuid.uuid4().hex}.mp3"
        output_path = temp_dir / filename
        
        # Synthesize in background thread
        def synthesize_audio():
            try:
                tts_service.synthesize_to_file_blocking(
                    text=text,
                    voice=voice.short_name,
                    rate=rate,
                    output_path=output_path
                )
            except Exception as e:
                print(f"Synthesis error: {e}")
        
        thread = threading.Thread(target=synthesize_audio, daemon=True)
        thread.start()
        thread.join()  # Wait for completion
        
        if output_path.exists():
            return jsonify({
                'success': True,
                'filename': filename,
                'message': 'Audio synthesized successfully'
            })
        else:
            return jsonify({'error': 'Failed to synthesize audio'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/audio/<filename>')
def get_audio(filename):
    """Serve synthesized audio files."""
    try:
        file_path = temp_dir / secure_filename(filename)
        if file_path.exists() and file_path.suffix == '.mp3':
            return send_file(file_path, mimetype='audio/mpeg')
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download/<filename>')
def download_audio(filename):
    """Download synthesized audio files."""
    try:
        file_path = temp_dir / secure_filename(filename)
        if file_path.exists() and file_path.suffix == '.mp3':
            return send_file(
                file_path,
                mimetype='audio/mpeg',
                as_attachment=True,
                download_name=filename
            )
        else:
            return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
