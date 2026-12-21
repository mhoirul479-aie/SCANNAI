# SCANNAI

SCANNAI adalah tool Python yang menggabungkan **safe test markers**
manual dengan marker tambahan yang dapat dihasilkan oleh AI. Marker
dibuat sebagai string penanda non-executable untuk membantu pengujian
scanner pada aplikasi atau lingkungan yang Anda miliki atau telah
mendapat izin untuk diuji.

> **Penggunaan bertanggung jawab:** Gunakan SCANNAI hanya pada sistem
> milik sendiri atau sistem yang secara eksplisit mengizinkan pengujian.
> Tool ini berfokus pada marker aman, bukan exploit.

## Fitur

-   Marker manual bawaan dan marker yang dapat dibaca dari file JSON.
-   Provider AI opsional: OpenAI, Anthropic Claude, Google Gemini, dan
    Ollama.
-   Urutan provider dapat diatur melalui CLI.
-   Validasi tipe marker berdasarkan whitelist.
-   Penggabungan marker dan penghapusan duplikasi.
-   Output terminal berwarna.
-   Ekspor hasil ke JSON.
-   AI augmentation hanya berjalan ketika `AUTHORIZED=2` dan opsi
    `--no-ai` tidak digunakan.

## Persyaratan

-   Python 3.10 atau lebih baru (disarankan).
-   Library provider yang digunakan dan `requests`.
-   API key untuk provider cloud (jika menggunakannya).
-   Ollama berjalan dan model tersedia lokal (jika menggunakan Ollama).

## Instalasi

Buka terminal di folder project, kemudian install dependency:

``` powershell
python -m pip install --upgrade openai anthropic google-genai requests python-dotenv
```

## Konfigurasi API key

Script membaca konfigurasi dari environment variables menggunakan
`os.environ`. Untuk memakai file `.env`, muat file tersebut dengan
`python-dotenv`.

Buat file `.env` di folder yang sama dengan `scannai.py`:

``` dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

CLAUDE_API_KEY=
ANTHROPIC_API_KEY=
CLAUDE_MODEL=claude-3-5-haiku-latest

GEMINI_API_KEY=
GOOGLE_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

AUTHORIZED=0

OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

Isi API key milik Anda untuk provider yang ingin digunakan saja. Jangan
membagikan API key dan jangan commit `.env` ke GitHub.

### Memuat `.env`

Tambahkan kode berikut di bagian atas `scannai.py`, setelah import:

``` python
from dotenv import load_dotenv

load_dotenv()
```

Pastikan `.env` berada di working directory saat script dijalankan.
Alternatifnya, Anda dapat menetapkan environment variables langsung
lewat PowerShell (contoh di bagian selanjutnya).

## Cara penggunaan

### 1. Jalankan marker manual tanpa AI

``` powershell
python scannai.py --no-ai
```

Ini menggunakan marker manual bawaan dan tidak mengirim request ke
provider AI.

### 2. Aktifkan AI augmentation

Atur nilai berikut pada `.env`:

``` dotenv
AUTHORIZED=2
```

Kemudian jalankan:

``` powershell
python scannai.py
```


``` powershell
python scannai.py --url http://exaample.com --orde-ai openai
```

Default urutan provider adalah `openai,claude,gemini,ollama`. Script
mencoba provider secara berurutan dan berhenti ketika salah satu
provider menghasilkan marker valid. Provider tanpa API key atau yang
gagal dapat dilewati.

> `AUTHORIZED=2` hanyalah flag aktivasi internal pada script; bukan
> autentikasi, verifikasi izin, atau mekanisme keamanan yang kuat.

### 3. Tentukan provider

Gunakan OpenAI saja:

``` powershell
python scannai.py --ai-order openai
```

Coba OpenAI lalu Gemini:

``` powershell
python scannai.py --ai-order openai,gemini
```

Claude lalu Ollama:

``` powershell
python scannai.py --ai-order claude,ollama
```

Provider yang didukung: `openai`, `claude`, `gemini`, `ollama`.

### 4. Atur jumlah marker dan timeout

Maksimal 5 marker per tipe:

``` powershell
python scannai.py --max 5
```

Timeout provider 15 detik:

``` powershell
python scannai.py --timeout 15
```

Gabungkan keduanya:

``` powershell
python scannai.py --max 5 --timeout 15
```

Nilai `--max` dan `--timeout` minimal 1.

### 5. Gunakan file marker manual sendiri

Buat file `manual_markers.json`, misalnya:

``` json
[
  {
    "type": "xss",
    "value": "SAFE_XSS_CUSTOM_01",
    "id": "custom_xss_01"
  },
  {
    "type": "sql",
    "value": "SAFE_SQL_CUSTOM_01",
    "id": "custom_sql_01"
  }
]
```

Jalankan tanpa AI:

``` powershell
python scannai.py --manual manual_markers.json --no-ai
```

Tipe harus sesuai whitelist di script: `xss`, `sql`, `ssti`, `lfi`,
`cmd`, `redir`, `reflect`, atau `xss reflect`. Nilai marker harus
non-kosong dan panjangnya kurang dari 400 karakter. Jika file gagal
dibaca atau tidak berisi item valid, script menggunakan marker default.

### 6. Simpan hasil ke JSON

Tanpa AI:

``` powershell
python scannai.py --no-ai --out results.json
```

Dengan AI:

``` powershell
python scannai.py --out results.json
```

Output ditampilkan di terminal dan ditulis ke `results.json`.

## Menggunakan environment variables di PowerShell

Jika tidak menggunakan `.env`, set variabel pada terminal yang sedang
aktif:

``` powershell
$env:OPENAI_API_KEY="API_KEY_ANDA"
$env:AUTHORIZED="2"
python scannai.py --ai-order openai
```

Variabel dengan `$env:` berlaku untuk sesi PowerShell tersebut.

## Ollama (lokal)

Pastikan Ollama berjalan dan model sudah tersedia. Contoh mengunduh
model:

``` powershell
ollama pull llama3.2
```

Konfigurasi:

``` dotenv
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

Lalu jalankan:

``` powershell
python scannai.py --ai-order ollama
```

## Referensi argumen CLI

  -----------------------------------------------------------------------
  Argumen                             Deskripsi
  ----------------------------------- -----------------------------------
  `--manual PATH`                     Path file JSON marker manual
                                      (opsional)

  `--ai-order PROVIDERS`              Urutan provider AI dipisahkan koma

  `--max N`                           Maksimum marker AI per tipe
                                      (default `2`)

  `--timeout N`                       Timeout tiap provider dalam detik
                                      (default `6`)

  `--no-ai`                           Menonaktifkan AI augmentation

  `--out PATH`                        Simpan hasil gabungan ke file JSON

  `--force-ai-manual TEXT`            Argumen reserved/opsional: saat ini
                                      tidak digunakan
  -----------------------------------------------------------------------

## Troubleshooting

-   **Tidak ada marker AI:** periksa API key, nama model, koneksi
    internet/provider, dan pastikan `AUTHORIZED=2`.
-   **AI tidak aktif:** periksa apakah `.env` sudah dimuat dengan
    `load_dotenv()` atau environment variable sudah disetel.
-   **Ollama gagal:** pastikan service Ollama berjalan, URL benar, dan
    model sudah diunduh.
-   **Module not found:** install dependency menggunakan perintah
    instalasi di atas.
-   **Output manual saja:** provider mungkin tidak menghasilkan respons
    JSON valid; script akan tetap mengembalikan marker manual.

## Lisensi

Tambahkan informasi lisensi sesuai lisensi yang Anda pilih untuk project
ini.