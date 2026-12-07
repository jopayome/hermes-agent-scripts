#!/usr/bin/env python3
import sys
import os
import datetime
import subprocess
from pathlib import Path

VOICE = 'es-CO-GonzaloNeural'
CACHE_DIR = Path('/root/.hermes/cache/audio')

def generar_audio(texto: str) -> str:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    tmp_mp3 = CACHE_DIR / f'temp_{timestamp}.mp3'
    final_ogg = CACHE_DIR / f'voz_{timestamp}.ogg'

    edge_tts_bin = '/usr/local/lib/hermes-agent/venv/bin/edge-tts'
    cmd_tts = [
        edge_tts_bin,
        '--voice', VOICE,
        '--text', texto,
        '--write-media', str(tmp_mp3)
    ]
    res_tts = subprocess.run(cmd_tts, capture_output=True, text=True, timeout=45)
    if res_tts.returncode != 0 or not tmp_mp3.exists() or tmp_mp3.stat().st_size == 0:
        sys.stderr.write(f'Error generando TTS con edge-tts: {res_tts.stderr}\n')
        sys.exit(1)

    cmd_ffmpeg = [
        'ffmpeg', '-y',
        '-i', str(tmp_mp3),
        '-c:a', 'libopus',
        '-b:a', '32k',
        '-vbr', 'on',
        str(final_ogg)
    ]
    res_ffmpeg = subprocess.run(cmd_ffmpeg, capture_output=True, text=True, timeout=45)
    
    if tmp_mp3.exists():
        tmp_mp3.unlink()

    if res_ffmpeg.returncode != 0 or not final_ogg.exists() or final_ogg.stat().st_size == 0:
        sys.stderr.write(f'Error convirtiendo a Opus con ffmpeg: {res_ffmpeg.stderr}\n')
        sys.exit(1)

    print('[[audio_as_voice]]')
    print(f'MEDIA:{final_ogg}')
    return str(final_ogg)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.stderr.write('Uso: python3 enviar_audio.py <texto>\n')
        sys.exit(1)
    
    texto = ' '.join(sys.argv[1:])
    generar_audio(texto)
