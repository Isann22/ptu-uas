# TTS Normalizer - Text-to-Speech Bahasa Indonesia

Script Python untuk sintesis suara bahasa Indonesia menggunakan model VITS dengan normalisasi teks khusus untuk bahasa Indonesia.

## Fitur

- **Normalisasi teks bahasa Indonesia** dengan konversi karakter khusus (sy→ʃ, ng→ŋ, dll)
- **Multi-speaker support** dengan mapping speaker dari file .pth
- **Input fleksibel** - dari teks langsung atau file
- **Batch processing** untuk multiple teks
- **Audio normalization** untuk kualitas output yang konsisten

## Screenshot Web Interface

Berikut adalah tampilan web interface untuk TTS Indonesia:

![Web Interface](screenshots/web-interface.png)

### Fitur Web Interface:
- **Text Input**: Area untuk memasukkan teks yang akan dikonversi
- **Speaker Selection**: Dropdown untuk memilih speaker voice
- **Phoneme Options**: Toggle untuk mengaktifkan fitur phoneme API
- **Audio Output**: Player untuk memutar hasil audio yang dihasilkan
- **IPA Phoneme Display**: Menampilkan representasi fonetik untuk debugging

## Model

Proyek ini menggunakan model TTS bahasa Indonesia yang dikembangkan oleh komunitas. Model yang digunakan adalah model VITS multi-speaker yang telah dilatih khusus untuk bahasa Indonesia dengan dataset audiobook dan data TTS berkualitas tinggi.

### Sumber Model

Model TTS yang digunakan dalam proyek ini berasal dari:
- **Repository**: [Wikidepia/indonesian-tts](https://github.com/Wikidepia/indonesian-tts/releases/)
- **Versi**: v1.2 - 80+ TTS Speakers
- **Dataset**: 4 jam dataset audiobook, 2000 sample Azure TTS, data TTS berkualitas tinggi untuk Jawa & Sunda
- **Arsitektur**: VITS (Variational Inference with adversarial learning for end-to-end Text-to-Speech)

### Download Model

Untuk menggunakan proyek ini, Anda perlu mendownload file model dari repository sumber:

1. Kunjungi [halaman releases](https://github.com/Wikidepia/indonesian-tts/releases/)
2. Download file model checkpoint (`.pth`)
3. Letakkan file model di folder `checkpoints/`
4. Update path model di konfigurasi sesuai nama file yang didownload

## Instalasi

### 1. Membuat Python Environment

Buat virtual environment dengan nama `coqui-env`:

```bash
# Menggunakan venv (Python 3.7+)
python3 -m venv coqui-env

# Atau menggunakan virtualenv
virtualenv coqui-env
```

### 2. Aktivasi Environment

Aktifkan environment yang telah dibuat:

```bash
# Linux/macOS
source coqui-env/bin/activate

# Windows
coqui-env\Scripts\activate
```

### 3. Install Dependencies

Install semua dependencies yang diperlukan:

```bash
# Upgrade pip terlebih dahulu
pip install --upgrade pip

# Install dependencies dari requirements.txt
pip install -r requirements.txt

# Atau install Coqui TTS secara manual
pip install TTS
```

### 4. Verifikasi Instalasi

Pastikan instalasi berhasil dengan menjalankan:

```bash
python -c "import TTS; print('TTS berhasil diinstall')"
```

## Penggunaan

### Sintesis dari teks langsung:
```bash
python tts_normalizer.py \
  --model checkpoints/checkpoint_1260000-inference.pth \
  --config config.json \
  --speakers speakers.pth \
  --speaker wibowo \
  --text "Coba cek voice VITS bahasa Indonesia." \
  --out hasil.wav
```

### Sintesis dari file teks:
```bash
python tts_normalizer.py \
  --model checkpoints/checkpoint_1260000-inference.pth \
  --config config.json \
  --speakers speakers.pth \
  --speaker wibowo \
  --file input.txt \
  --out hasil.wav
```

## Parameter

- `--model`: Path ke model checkpoint (.pth)
- `--config`: Path ke file konfigurasi (config.json)
- `--speakers`: Path ke file mapping speaker (speakers.pth)
- `--speaker`: Nama speaker (contoh: wibowo)
- `--text`: Teks input langsung
- `--file`: File berisi teks (1 kalimat per baris)
- `--out`: Output file WAV (default: output.wav)

## Normalisasi Teks

Script ini melakukan normalisasi khusus untuk bahasa Indonesia:
- `sy` → `ʃ`
- `ng` → `ŋ`
- `c` → `tʃ`
- `v` → `f`
- `q` → `k`
- `y` → `j`
- `g` → `ɡ`

## Troubleshooting

### Error AttributeError: 'TTS' object has no attribute 'is_multi_lingual'

Masalah ini telah diperbaiki dengan mengganti penggunaan `TTS.api.TTS` dengan `TTS.utils.synthesizer.Synthesizer` yang lebih stabil.

## Output

Script akan menghasilkan:
- File audio WAV dengan kualitas 22kHz
- Log processing yang menampilkan teks asli dan hasil normalisasi
- Informasi waktu processing dan real-time factor

## Contoh Output
```
✅ hasil.wav | Input:'Coba cek voice VITS bahasa Indonesia.' -> Clean:'tʃoba tʃek foitʃe fits bahasa indonesia.'
```

## Docker Deployment

### Menggunakan Docker Compose (Recommended)

1. **Build dan jalankan container:**
```bash
docker-compose up --build
```

2. **Jalankan TTS dengan teks langsung:**
```bash
docker-compose run --rm tts-indonesian python tts_normalizer.py \
  --model checkpoints/checkpoint_1260000-inference.pth \
  --config config.json \
  --speakers speakers.pth \
  --speaker wibowo \
  --text "Selamat datang di TTS bahasa Indonesia" \
  --out output/welcome.wav
```

3. **Jalankan TTS dari file teks:**
```bash
# Buat file input/texts.txt terlebih dahulu
echo "Halo, ini adalah test TTS bahasa Indonesia." > input/texts.txt
echo "Teknologi text-to-speech sangat membantu." >> input/texts.txt

# Jalankan batch processing
docker-compose run --rm tts-indonesian python tts_normalizer.py \
  --model checkpoints/checkpoint_1260000-inference.pth \
  --config config.json \
  --speakers speakers.pth \
  --speaker wibowo \
  --file input/texts.txt \
  --out output/batch_output.wav
```

### Menggunakan Docker Manual

1. **Build image:**
```bash
docker build -t tts-indonesian .
```

2. **Jalankan container:**
```bash
docker run --rm -v $(pwd)/output:/app/output tts-indonesian python tts_normalizer.py \
  --model checkpoints/checkpoint_1260000-inference.pth \
  --config config.json \
  --speakers speakers.pth \
  --speaker wibowo \
  --text "Halo dunia dari Docker" \
  --out output/docker_test.wav
```

### Volume Mapping

- `./output:/app/output` - Folder output untuk file audio yang dihasilkan
- `./input:/app/input:ro` - Folder input untuk file teks (read-only)
- `.:/app/workspace:ro` - Mount seluruh project untuk development (read-only)

### Resource Requirements

- **Memory**: Minimum 2GB, Recommended 4GB
- **CPU**: Minimum 1 core, Recommended 2+ cores
- **Storage**: ~3GB untuk image dan dependencies

### Environment Variables

- `PYTHONPATH=/app` - Python path untuk aplikasi
- `PYTHONUNBUFFERED=1` - Output langsung tanpa buffering

### Tips Docker

1. **Untuk development**, gunakan interactive mode:
```bash
docker-compose run --rm -it tts-indonesian bash
```

2. **Untuk production**, edit `docker-compose.yml` dan uncomment command yang sesuai

3. **Monitoring resource usage:**
```bash
docker stats tts-id-container
```

## Integrasi dengan n8n

Proyek ini menyediakan REST API yang dapat diintegrasikan dengan n8n untuk automasi workflow. API server dapat dijalankan menggunakan Docker.

### Menjalankan API Server

```bash
# Menggunakan Docker Compose
docker-compose up tts-api

# Atau manual
docker run -p 5001:5001 -v $(pwd)/output:/app/output tts-indonesian python tts_api_server.py
```

API server akan berjalan di `http://localhost:5001`

### Endpoint API

#### 1. Health Check
```
GET /health
```
Response: `{"status": "healthy", "timestamp": "..."}`

#### 2. Daftar Speaker
```
GET /speakers
```
Response: `{"speakers": ["wibowo", "lana", ...]}`

#### 3. Sintesis Suara (Base64)
```
POST /synthesize
Content-Type: application/json

{
  "text": "Halo, ini adalah tes TTS",
  "speaker": "wibowo",
  "return_audio": true
}
```
Response: `{"audio_base64": "UklGRi...", "filename": "output_xxx.wav"}`

#### 4. Sintesis Suara (File)
```
POST /synthesize
Content-Type: application/json

{
  "text": "Halo, ini adalah tes TTS",
  "speaker": "wibowo",
  "return_audio": false
}
```
Response: `{"message": "Audio generated successfully", "filename": "output_xxx.wav"}`

### Konfigurasi n8n

1. **HTTP Request Node**: Gunakan untuk memanggil API endpoint
   - Method: POST
   - URL: `http://localhost:5001/synthesize`
   - Headers: `Content-Type: application/json`
   - Body: JSON dengan parameter `text`, `speaker`, dan `return_audio`

2. **Contoh Workflow n8n**:
   ```json
   {
     "text": "{{$json.message}}",
     "speaker": "wibowo",
     "return_audio": true
   }
   ```

3. **Menggunakan Audio Base64**: Audio yang dikembalikan dalam format base64 dapat langsung digunakan atau disimpan ke file

4. **Error Handling**: API mengembalikan status code HTTP yang sesuai:
   - 200: Sukses
   - 400: Bad Request (parameter tidak valid)
   - 500: Internal Server Error

### Environment Variables untuk API

- `HOST`: Host untuk API server (default: 0.0.0.0)
- `PORT`: Port untuk API server (default: 5000)
- `TTS_MODEL_PATH`: Path ke model TTS
- `TTS_CONFIG_PATH`: Path ke config file
- `TTS_SPEAKERS_PATH`: Path ke speakers file

### Contoh Integrasi

```javascript
// Contoh request dari n8n HTTP Request node
const response = await fetch('http://localhost:5001/synthesize', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    text: 'Selamat datang di sistem otomatis kami',
    speaker: 'wibowo',
    return_audio: true
  })
});

const result = await response.json();
// result.audio_base64 berisi audio dalam format base64
```

## TTS Phoneme API Server

API server dengan pre-phonemize menggunakan espeak-ng (IPA) untuk kontrol fonetik yang lebih akurat.

### Fitur Phoneme API

- **espeak-ng IPA conversion**: Konversi teks ke IPA sebelum synthesis
- **Phonetic accuracy control**: Kontrol pengucapan yang lebih presisi
- **Multi-speaker support**: Dukungan 83+ speaker
- **Sentence splitting**: Pemisahan kalimat otomatis
- **Base64 dan file output**: Format output fleksibel

### Menjalankan Phoneme API Server

```bash
# Lokal
source coqui-env/bin/activate
python tts_phoneme_api_server.py

# Docker
docker-compose up tts-phoneme-api
```

Server akan berjalan di `http://localhost:5001` (lokal) atau `http://localhost:5002` (Docker).

### Endpoints Phoneme API

#### 1. Health Check
```bash
curl -X GET http://localhost:5001/health
```

#### 2. List Speakers
```bash
curl -X GET http://localhost:5001/speakers
```

#### 3. Convert to IPA Phonemes Only
```bash
curl -X POST http://localhost:5001/phoneme \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Yanti suka yoga dan ayam",
    "keep_y_as_y": false,
    "split_sentences": true
  }'
```

#### 4. TTS dengan Phoneme Processing
```bash
curl -X POST http://localhost:5001/synthesize \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Halo, saya suka yoga",
    "speaker": "gadis",
    "format": "base64",
    "keep_y_as_y": false,
    "split_sentences": true,
    "gap_seconds": 0.2
  }'
```

#### 5. TTS Return File
```bash
curl -X POST http://localhost:5001/synthesize/file \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Selamat pagi Indonesia",
    "speaker": "wibowo",
    "keep_y_as_y": false
  }' \
  --output audio.wav
```

### Parameter Phoneme API

- `text`: Teks yang akan dikonversi (required)
- `speaker`: Nama speaker (default: "wibowo")
- `format`: Format output "base64" atau "file" (default: "base64")
- `keep_y_as_y`: Pertahankan 'y' sebagai 'y' bukan 'j' (default: false)
- `split_sentences`: Split kalimat panjang (default: true)
- `gap_seconds`: Jeda antar segmen dalam detik (default: 0.2)

### Perbedaan dengan API Biasa

| Fitur | TTS API (Port 5000) | TTS Phoneme API (Port 5001) |
|-------|---------------------|------------------------------|
| Normalisasi | tts_normalizer.py | espeak-ng IPA |
| Kontrol Fonetik | Terbatas | Sangat Akurat |
| Pengucapan 'y' | Standar | Dapat dikontrol |
| Processing | Langsung | Pre-phonemize |
| Cocok untuk | Umum | Kontrol presisi |

### Contoh Response Phoneme API

```json
{
  "success": true,
  "original_text": "Yanti suka yoga",
  "speaker": "gadis",
  "keep_y_as_y": false,
  "phoneme_results": [
    {
      "original": "Yanti suka yoga",
      "ipa_raw": "jˈanti sˈuka jˈoɡa",
      "ipa_clean": "jˈanti sˈuka jˈoɡa"
    }
  ],
  "processing_time": 0.527,
  "audio_base64": "UklGRi...",
  "mime_type": "audio/wav"
}
```

## Web Interface

Proyek ini menyediakan web interface modern yang memudahkan penggunaan TTS tanpa perlu command line.

### Menjalankan Web Interface

```bash
# Menggunakan Docker Compose (Recommended)
docker-compose up

# Atau manual untuk development
cd web
npm install
npm run dev
```

Web interface akan tersedia di:
- **Production**: `http://localhost:8080` (Docker)
- **Development**: `http://localhost:3001` (npm dev)

### Fitur Web Interface

#### 1. Mode API Selection
- **Standard TTS API**: Menggunakan normalisasi teks standar
- **Phoneme TTS API**: Menggunakan espeak-ng IPA untuk kontrol fonetik presisi

#### 2. Speaker Selection
- Dropdown dengan 83+ speaker yang tersedia
- Preview nama speaker sebelum synthesis

#### 3. Text Input
- Text area untuk input teks yang akan dikonversi
- Support multi-line dan teks panjang

#### 4. Phoneme Options (Mode Phoneme API)
- **Keep Y as Y**: Pertahankan huruf 'y' sebagai 'y' (tidak dikonversi ke 'j')
- **Split Sentences**: Otomatis memisahkan kalimat panjang
- **Gap Between Sentences**: Kontrol jeda antar kalimat (0-2 detik)

#### 5. Audio Player
- Built-in audio player dengan kontrol play/pause
- Download button untuk menyimpan file audio
- Progress bar dan durasi audio

#### 6. Phoneme Analysis (Mode Phoneme API)
- Tampilan hasil konversi IPA phoneme
- Toggle untuk show/hide detail analisis
- Perbandingan teks asli vs IPA result

### Teknologi Web Interface

- **Framework**: Next.js 14 dengan App Router
- **Styling**: Tailwind CSS
- **Icons**: Lucide React
- **API Integration**: Fetch API dengan proxy routing
- **Responsive**: Mobile-friendly design

### API Routing

Web interface menggunakan Next.js rewrite rules untuk routing API:

```javascript
// next.config.js
rewrites: [
  {
    source: '/api/phoneme/:path*',
    destination: 'http://localhost:5001/:path*' // Phoneme API
  },
  {
    source: '/api/:path*', 
    destination: 'http://localhost:5000/:path*' // Standard API
  }
]
```

### Development Setup

1. **Install dependencies**:
```bash
cd web
npm install
```

2. **Start development server**:
```bash
npm run dev
```

3. **Ensure API servers are running**:
```bash
# Terminal 1: Standard API
python tts_api_server.py

# Terminal 2: Phoneme API  
python tts_phoneme_api_server.py
```

### Production Deployment

```bash
# Build dan deploy dengan Docker
docker-compose up --build

# Atau manual build
cd web
npm run build
npm start
```

### Environment Configuration

- **Development**: API endpoints menggunakan `localhost`
- **Production**: API endpoints menggunakan Docker container names
- **Ports**: Web (8080), Standard API (5000), Phoneme API (5001)

### Troubleshooting Web Interface

1. **API Connection Error**: Pastikan kedua API server berjalan
2. **Speaker Loading Failed**: Periksa koneksi ke `/api/speakers` endpoint
3. **Audio Generation Failed**: Cek log API server untuk error details
4. **Phoneme Analysis Empty**: Pastikan Phoneme API mode aktif dan espeak-ng terinstall

## 1. Perkenalan
Halo, nama saya Deni. Saya sedang mencoba membuat dataset suara pribadi untuk melatih model text to speech. 
Dalam proses ini, saya harus membaca banyak kalimat dengan intonasi yang jelas, tenang, dan konsisten.
Tujuannya adalah agar komputer bisa meniru suara saya dengan kualitas yang baik.

## 2. Cerita Ringan
Pagi ini, saya duduk di ruang kerja dengan secangkir kopi hangat. 
Udara terasa segar, cahaya matahari masuk melalui jendela, dan suasana benar-benar mendukung untuk belajar sesuatu yang baru.
Saya percaya, dengan latihan dan eksperimen, teknologi dapat membantu banyak orang.

## 3. Tentang Teknologi
Kecerdasan buatan kini semakin berkembang. 
Salah satu bidang yang menarik adalah text to speech, yaitu teknologi yang mampu mengubah teks menjadi suara.
Teknologi ini tidak hanya bermanfaat untuk asisten virtual, tetapi juga untuk audiobook, navigasi, dan bahkan layanan pelanggan.
Bayangkan, sebuah sistem komputer bisa berbicara menggunakan suara saya sendiri.

## 4. Refleksi
Proses pelatihan memang membutuhkan waktu. 
Namun setiap langkah adalah bagian penting dari perjalanan.
Semakin banyak data suara yang direkam, semakin baik pula hasil yang akan diperoleh.
Saya merasa bersemangat, karena dengan suara saya, teknologi ini akan terdengar lebih personal.

## 5. Penutup
Terima kasih telah mengikuti perjalanan saya dalam proses perekaman suara ini.
Semoga hasilnya bermanfaat, tidak hanya untuk saya, tetapi juga untuk orang lain yang ingin mengembangkan teknologi suara.
Mari kita lanjutkan eksperimen ini dengan penuh semangat dan konsistensi.

