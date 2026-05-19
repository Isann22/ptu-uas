#!/usr/bin/env python3
"""
TTS Phoneme API Server untuk integrasi dengan n8n
Menyediakan REST API endpoint untuk text-to-speech bahasa Indonesia dengan pre-phonemize espeak-ng (IPA)

Perbedaan dengan tts_api_server.py:
- Menggunakan espeak-ng untuk konversi fonetik yang lebih akurat
- Memberikan kontrol yang lebih baik terhadap pengucapan
- Mendukung opsi keep_y_as_y untuk eksperimen fonetik
"""

import os
import json
import base64
import tempfile
import subprocess
import unicodedata
import re
import shutil
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import torch
import numpy as np
from TTS.utils.synthesizer import Synthesizer
import logging
from datetime import datetime
import io
import soundfile as sf
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
try:
    import librosa
    import librosa.display
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logger_temp = logging.getLogger(__name__)
    logger_temp.warning("librosa tidak tersedia. Fitur MFCC tidak aktif.")

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for n8n integration

# Global variables for TTS model
synthesizer = None
speakers_dict = {}

# ====== Konfigurasi karakter yang diizinkan (sesuai dengan config.json)
# Model vocabulary: "abdefhijklmnoprstuwxzŋɔəɛɡɪɲʃʊʒʔˈ" + punctuations " !,.?"
# Catatan: Model TIDAK mendukung 'y' - espeak akan mengkonversi 'y' -> 'j' yang sudah ada dalam vocab
ALLOWED = set("abdefhijklmnoprstuwxzŋɔəɛɡɪɲʃʊʒʔˈ !,.?")

def ensure_espeak():
    """Pastikan espeak-ng tersedia"""
    if shutil.which("espeak-ng") is None:
        raise SystemExit(
            "[!] espeak-ng tidak ditemukan. macOS: brew install espeak-ng\n"
            "    Atau pasang sesuai OS kamu, lalu jalankan ulang."
        )

def espeak_ipa_id(text: str) -> str:
    """Panggil espeak-ng untuk dapatkan IPA (Bahasa Indonesia)."""
    try:
        res = subprocess.run(
            ["espeak-ng", "-v", "id", "--ipa", "-q", text],
            check=True, capture_output=True, text=True
        )
        return res.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"espeak-ng error: {e.stderr or e}")
        raise

def clean_ipa_for_model(ipa: str, keep_y_as_y: bool = False) -> str:
    """Bersihkan simbol dari espeak agar cocok dengan vocab model."""
    t = unicodedata.normalize("NFKC", ipa.lower())

    # Buang diakritik combining (mis.  ̪  ̃  ̥)
    t = re.sub(r"[\u0300-\u036f]", "", t)

    # Hapus tanda panjang vokal /ː/
    t = t.replace("ː", "")

    # Ikat afrikat → tanpa tie-bar
    t = t.replace("t͡ʃ", "tʃ").replace("d͡ʒ", "dʒ")

    # Pastikan 'g' → ɡ (U+0261)
    t = t.replace("g", "ɡ")

    # Jaga-jaga untuk ny/ng (biasanya espeak sudah benar)
    t = t.replace("ny", "ɲ").replace("ng", "ŋ")
    
    # Opsi untuk mempertahankan 'y' sebagai 'y' (bukan 'j')
    if keep_y_as_y:
        # Kembalikan 'j' yang berasal dari 'y' menjadi 'y'
        # Ini heuristik sederhana, mungkin perlu penyesuaian
        t = re.sub(r'\bj([aeiouəɛɔɪʊ])', r'y\1', t)  # j di awal suku kata
        t = re.sub(r'([aeiouəɛɔɪʊ])j([aeiouəɛɔɪʊ])', r'\1y\2', t)  # j di tengah vokal

    # Filter hanya karakter yang dikenali model
    out = []
    for ch in t:
        if ch in ALLOWED:
            out.append(ch)
        elif ch in ("\n", "\t"):
            out.append(" ")
        # Skip karakter yang tidak dikenali
    
    return "".join(out).strip()

def smart_split_sentences(text: str):
    """Split teks menjadi kalimat-kalimat pendek untuk synthesis yang lebih baik."""
    # Pisah berdasarkan tanda baca utama
    sentences = re.split(r'[.!?]+', text)
    
    result = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # Jika kalimat terlalu panjang (>100 karakter), split lagi berdasarkan koma
        if len(sentence) > 100:
            parts = re.split(r'[,;]+', sentence)
            for part in parts:
                part = part.strip()
                if part:
                    result.append(part)
        else:
            result.append(sentence)
    
    return result

def generate_mfcc_image(audio: np.ndarray, sr: int, n_mfcc: int = 13) -> str:
    """
    Hasilkan visualisasi MFCC dari audio numpy array.
    Return: base64-encoded PNG string.
    """
    if not LIBROSA_AVAILABLE:
        raise RuntimeError("librosa tidak terinstall. Jalankan: pip install librosa")

    # Hitung MFCC
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=n_mfcc)

    # Plot
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')

    img = librosa.display.specshow(
        mfcc,
        x_axis='time',
        sr=sr,
        ax=ax,
        cmap='magma'
    )

    cbar = fig.colorbar(img, ax=ax, format='%+2.0f')
    cbar.ax.yaxis.set_tick_params(color='#475569')
    plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color='#475569')

    ax.set_title('MFCC (Mel-frequency Cepstral Coefficients)', color='#1e293b', fontsize=13, pad=10)
    ax.set_xlabel('Waktu (detik)', color='#475569', fontsize=11)
    ax.set_ylabel('Koefisien MFCC', color='#475569', fontsize=11)
    ax.tick_params(colors='#475569')
    for spine in ax.spines.values():
        spine.set_edgecolor('#cbd5e1')

    plt.tight_layout(pad=1.5)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=120, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def load_tts_model():
    """Load TTS model dan speakers"""
    global synthesizer, speakers_dict
    
    try:
        model_path = os.getenv('TTS_MODEL_PATH', 'checkpoints/checkpoint_1260000-inference.pth')
        config_path = os.getenv('TTS_CONFIG_PATH', 'config.json')
        speakers_path = os.getenv('TTS_SPEAKERS_PATH', 'speakers.pth')
        
        logger.info(f"Loading TTS model from {model_path}")
        logger.info(f"Loading config from {config_path}")
        logger.info(f"Loading speakers from {speakers_path}")
        
        # Pastikan espeak-ng tersedia
        ensure_espeak()
        
        # Load synthesizer
        synthesizer = Synthesizer(
            tts_checkpoint=model_path,
            tts_config_path=config_path,
            tts_speakers_file=speakers_path,
            use_cuda=torch.cuda.is_available()
        )
        
        # Load speakers dictionary
        speakers_dict = torch.load(speakers_path, map_location='cpu')
        
        logger.info(f"Available speakers: {list(speakers_dict.keys())}")
        logger.info("TTS Phoneme model loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to load TTS model: {str(e)}")
        return False

@app.route('/', methods=['GET'])
def root():
    """Root endpoint dengan informasi API"""
    return jsonify({
        'service': 'TTS Phoneme API Server',
        'version': '1.1.0',
        'description': 'Text-to-Speech API dengan pre-phonemize espeak-ng (IPA) untuk bahasa Indonesia',
        'endpoints': {
            '/health': 'Health check',
            '/speakers': 'List available speakers',
            '/synthesize': 'Main TTS endpoint dengan phoneme processing (include mfcc_image)',
            '/synthesize/file': 'TTS dengan output file',
            '/phoneme': 'Convert text to IPA phonemes only',
            '/mfcc': 'Generate MFCC visualisasi dari audio base64'
        },
        'features': [
            'espeak-ng IPA conversion',
            'Phonetic accuracy control',
            'Multi-speaker support',
            'Sentence splitting',
            'Base64 and file output',
            'MFCC visualization'
        ],
        'librosa_available': LIBROSA_AVAILABLE
    })

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model_loaded': synthesizer is not None,
        'espeak_available': shutil.which("espeak-ng") is not None,
        'speakers_count': len(speakers_dict),
        'timestamp': datetime.now().isoformat()
    })

@app.route('/speakers', methods=['GET'])
def get_speakers():
    target_keys = ["JV-05522", "JV-01392"]

    filtered_dict = {key: speakers_dict[key] for key in target_keys if key in speakers_dict}
    """Get list of available speakers"""
    return jsonify({
        'speakers': list(filtered_dict.keys()),
        'count': len(filtered_dict)
    })

@app.route('/synthesize', methods=['POST'])
def synthesize_speech():
    """Main TTS endpoint dengan phoneme processing"""
    try:
        if synthesizer is None:
            return jsonify({'error': 'TTS model not loaded'}), 500
            
        # Parse request
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
            
        text = data.get('text', '').strip()
        speaker = data.get('speaker_id') or data.get('speaker', 'wibowo')
        return_format = data.get('format', 'base64')  # base64 atau file
        keep_y_as_y = data.get('keep_y_as_y', False)
        split_sentences = data.get('split_sentences', True)
        gap_seconds = data.get('gap_seconds', 0.2)
        
        if not text:
            return jsonify({'error': 'Text is required'}), 400
            
        if speaker not in speakers_dict:
            available_speakers = list(speakers_dict.keys())
            return jsonify({
                'error': f'Speaker "{speaker}" not found',
                'available_speakers': available_speakers
            }), 400
        
        logger.info(f"Synthesizing with phoneme processing: '{text}' with speaker '{speaker}'")
        
        # Split sentences jika diminta
        texts = smart_split_sentences(text) if split_sentences else [text]
        
        # Get sample rate from config
        try:
            sr = int(synthesizer.tts_config.audio.sample_rate)
        except Exception:
            sr = 22050  # fallback
            logger.warning(f"Could not read sample_rate from config. Using fallback {sr} Hz.")
        
        # Generate speech untuk setiap segmen
        start_time = datetime.now()
        wavs = []
        phoneme_results = []
        
        for txt in texts:
            try:
                # Convert to IPA
                ipa = espeak_ipa_id(txt)
                clean = clean_ipa_for_model(ipa, keep_y_as_y=keep_y_as_y)
                
                phoneme_results.append({
                    'original': txt,
                    'ipa_raw': ipa,
                    'ipa_clean': clean
                })
                
                logger.info(f"[IPA] '{txt}' -> '{clean}'")
                
                # Generate speech
                y = synthesizer.tts(text=clean, speaker_name=speaker)
                y = np.asarray(y, dtype=np.float32).flatten()
                wavs.append(y)
                
            except Exception as e:
                logger.error(f"Error processing segment '{txt}': {str(e)}")
                phoneme_results.append({
                    'original': txt,
                    'error': str(e)
                })
                # Continue dengan segmen lainnya
        
        if not wavs:
            return jsonify({'error': 'No audio segments were generated successfully'}), 500
        
        # Gabung audio dengan gap
        gap = np.zeros(int(gap_seconds * sr), dtype=np.float32)
        audio = []
        for w in wavs:
            audio += [w, gap]
        audio = np.concatenate(audio) if audio else gap
        
        # Normalisasi ringan
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0:
            audio = 0.98 * audio / peak
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        # Convert to bytes
        audio_buffer = io.BytesIO()
        sf.write(audio_buffer, audio, sr, format='WAV')
        audio_bytes = audio_buffer.getvalue()
        
        # Generate MFCC image
        mfcc_image_b64 = None
        if LIBROSA_AVAILABLE:
            try:
                mfcc_image_b64 = generate_mfcc_image(audio, sr)
            except Exception as mfcc_err:
                logger.warning(f"Gagal generate MFCC: {mfcc_err}")

        response_data = {
            'success': True,
            'original_text': text,
            'speaker': speaker,
            'keep_y_as_y': keep_y_as_y,
            'split_sentences': split_sentences,
            'gap_seconds': gap_seconds,
            'segments_count': len(texts),
            'successful_segments': len(wavs),
            'phoneme_results': phoneme_results,
            'processing_time': processing_time,
            'audio_length': len(audio) / sr,  # duration in seconds
            'sample_rate': sr,
            'timestamp': datetime.now().isoformat(),
            'mfcc_image': mfcc_image_b64,
            'mfcc_available': LIBROSA_AVAILABLE
        }
        
        if return_format == 'base64':
            # Return base64 encoded audio
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            response_data['audio_base64'] = audio_base64
            response_data['mime_type'] = 'audio/wav'
            
        elif return_format == 'file':
            # Save to temporary file and return file path
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                tmp_file.write(audio_bytes)
                response_data['file_path'] = tmp_file.name
                
        logger.info(f"✅ Phoneme synthesis completed in {processing_time:.2f}s")
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Error in phoneme synthesis: {str(e)}")
        return jsonify({
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@app.route('/mfcc', methods=['POST'])
def get_mfcc():
    """
    Endpoint khusus untuk generate MFCC dari audio base64.
    Body JSON: { "audio_base64": "...", "mime_type": "audio/wav" }
    Return: { "mfcc_image": "<base64 PNG>", "sample_rate": int, "duration": float }
    """
    if not LIBROSA_AVAILABLE:
        return jsonify({'error': 'librosa tidak terinstall di server. Jalankan: pip install librosa'}), 501

    try:
        data = request.get_json()
        if not data or 'audio_base64' not in data:
            return jsonify({'error': 'Field audio_base64 diperlukan'}), 400

        audio_bytes = base64.b64decode(data['audio_base64'])
        audio_buf = io.BytesIO(audio_bytes)

        audio_array, sr = sf.read(audio_buf, dtype='float32')
        # Jika stereo, ambil channel pertama
        if audio_array.ndim > 1:
            audio_array = audio_array[:, 0]

        n_mfcc = int(data.get('n_mfcc', 13))
        mfcc_b64 = generate_mfcc_image(audio_array, sr, n_mfcc=n_mfcc)

        return jsonify({
            'success': True,
            'mfcc_image': mfcc_b64,
            'mime_type': 'image/png',
            'sample_rate': sr,
            'duration': len(audio_array) / sr,
            'n_mfcc': n_mfcc
        })

    except Exception as e:
        logger.error(f"Error generating MFCC: {str(e)}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    import sys
    
    logger.info("Starting TTS Phoneme API Server...")
    
    if load_tts_model():
        logger.info("✅ TTS Phoneme model loaded successfully")
    else:
        logger.error("❌ Failed to load TTS model")
        sys.exit(1)
    
    # Server configuration
    port = int(os.getenv('PORT', 5001))  # Default port 5001 untuk phoneme API
    host = os.getenv('HOST', '0.0.0.0')
    
    logger.info(f"🚀 Starting Phoneme API server on {host}:{port}")
    logger.info("📝 Available endpoints:")
    logger.info("   GET  /           - API information")
    logger.info("   GET  /health     - Health check")
    logger.info("   GET  /speakers   - List speakers")
    logger.info("   POST /phoneme    - Convert to IPA only")
    logger.info("   POST /synthesize - Main TTS with phonemes + MFCC")
    logger.info("   POST /synthesize/file - TTS return file")
    logger.info("   POST /mfcc       - Generate MFCC dari audio base64")
    logger.info(f"   librosa: {'✅ tersedia' if LIBROSA_AVAILABLE else '❌ tidak tersedia (pip install librosa)'}")
    
    app.run(host=host, port=port, debug=False)