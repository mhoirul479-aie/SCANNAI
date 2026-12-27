# SCANNAI

**SCANNAI** adalah tool Python yang menggabungkan *safe test markers* manual dengan marker tambahan yang dapat dihasilkan oleh AI. Marker berupa string penanda **non-executable** untuk membantu pengujian scanner pada aplikasi atau lingkungan yang Anda miliki atau telah mendapat izin untuk diuji.

> **Penggunaan bertanggung jawab:** Gunakan SCANNAI hanya pada sistem milik sendiri atau sistem yang secara eksplisit mengizinkan pengujian. SCANNAI berfokus pada marker aman, bukan exploit.

## Features

- Built-in manual markers and custom markers from external JSON files.
- Optional AI provider support: OpenAI, Anthropic Claude, Google Gemini, and Ollama.
- Configurable AI provider execution order through CLI.
- Marker type validation using a whitelist.
- Marker merging and duplicate removal.
- Colored terminal output.
- JSON result export.
- AI augmentation is enabled only when `AUTHORIZED=2` and `--no-ai` is not specified.

## Requirements

- Python 3.10 or newer (recommended).
- Python dependencies for the selected AI providers.
- `requests`.
- API keys for cloud providers (if used).
- A running Ollama service and an available local model (if using Ollama).

## Installation

Open a terminal in the project directory and install the dependencies:

```powershell
python -m pip install --upgrade openai anthropic google-genai requests python-dotenv
```

Unused provider packages do not need to be installed. The `python-dotenv` package is required when loading configuration from a `.env` file.

## Configuration

### Environment Variables

Create a `.env` file in the project directory, alongside `scannai.py`:

```dotenv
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

Fill in only the API keys for the providers you intend to use.

**Security Notes:**
- Never share your API keys publicly.
- Never commit your `.env` file to GitHub.
- Make sure `.env` is included in your `.gitignore` file.

### Loading `.env`

The script reads environment variables through `os.environ`. To load variables from `.env`, add the following code to the import section of `scannai.py`:

```python
from dotenv import load_dotenv

load_dotenv()
```

Ensure that `.env` is located in the working directory when the script is executed. Alternatively, environment variables can be configured directly through PowerShell.

> **Important:** `AUTHORIZED=2` is only an internal activation flag in the script. It is not authentication, permission verification, or a strong security mechanism.

## Usage

### 1. Run Manual Markers Without AI

```powershell
python scannai.py --no-ai
```

This command uses built-in manual markers and does not send requests to AI providers.

### 2. Enable AI Augmentation

Set the following value in your `.env` file:

```dotenv
AUTHORIZED=2
```

Then run:

```powershell
python scannai.py
```

Example of running the tool against a URL:

```powershell
python scannai.py --url http://example.com --ai-order openai
```

The default provider order is:

```text
openai,claude,gemini,ollama
```

The script attempts providers sequentially and stops when a provider generates valid markers. Providers without API keys or providers that fail may be skipped.

### 3. Select AI Providers

Use OpenAI only:

```powershell
python scannai.py --ai-order openai
```

Try OpenAI followed by Gemini:

```powershell
python scannai.py --ai-order openai,gemini
```

Try Claude followed by Ollama:

```powershell
python scannai.py --ai-order claude,ollama
```

Supported providers:

- `openai`
- `claude`
- `gemini`
- `ollama`

### 4. Configure Marker Count and Timeout

Set a maximum of 5 markers per type:

```powershell
python scannai.py --max 5
```

Set the provider timeout to 15 seconds:

```powershell
python scannai.py --timeout 15
```

Combine both options:

```powershell
python scannai.py --max 5 --timeout 15
```

The minimum values for `--max` and `--timeout` are `1`.

Default values:

| Parameter | Default |
|---|---:|
| `--max` | 2 markers |
| `--timeout` | 6 seconds |

### 5. Use Custom Manual Marker JSON

Create a file named `manual_markers.json`:

```json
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

Run the script without AI augmentation:

```powershell
python scannai.py --manual manual_markers.json --no-ai
```

Marker types must match the whitelist defined in the script:

- `xss`
- `sql`
- `ssti`
- `lfi`
- `cmd`
- `redir`
- `reflect`
- `xss reflect`

Marker values must be non-empty and shorter than 400 characters.

If the JSON file cannot be read or does not contain valid items, the script falls back to the default manual markers.

### 6. Export Results to JSON

Run without AI:

```powershell
python scannai.py --no-ai --out results.json
```

Run with AI augmentation:

```powershell
python scannai.py --out results.json
```

When AI augmentation is used, ensure `AUTHORIZED=2` is configured.

The results are displayed in the terminal and saved to `results.json`.

## PowerShell Environment Variables

If you do not want to use a `.env` file, configure environment variables directly in the active PowerShell session:

```powershell
$env:OPENAI_API_KEY="YOUR_API_KEY"
$env:AUTHORIZED="2"

python scannai.py --ai-order openai
```

Variables defined using `$env:` apply only to the current PowerShell session.

## Ollama (Local AI)

Ensure Ollama is running and the required model is available locally.

Example of downloading a model:

```powershell
ollama pull llama3.2
```

Configure the following variables in `.env`:

```dotenv
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

Run SCANNAI using Ollama:

```powershell
python scannai.py --ai-order ollama
```

Ensure `AUTHORIZED=2` is configured if required to activate AI augmentation.

## CLI Arguments

| Argument | Description |
|---|---|
| `--url URL` | Target URL used by the script. |
| `--manual PATH` | Optional path to a custom manual marker JSON file. |
| `--ai-order PROVIDERS` | AI provider execution order, separated by commas. |
| `--max N` | Maximum AI-generated markers per type. Default: `2`. |
| `--timeout N` | Timeout for each provider in seconds. Default: `6`. |
| `--no-ai` | Disable AI augmentation. |
| `--out PATH` | Export combined results to a JSON file. |
| `--force-ai-manual TEXT` | Reserved optional argument; currently unused. |

## Troubleshooting

### No AI Markers Generated

- Check whether the API key is configured correctly.
- Verify the configured model name.
- Check the provider connection.
- Ensure `AUTHORIZED=2` is set.

### AI Augmentation Is Not Enabled

- Ensure `.env` is loaded using `load_dotenv()`.
- Verify that the environment variables are correctly configured.
- Check whether `--no-ai` was specified.

### Ollama Connection Failed

- Ensure the Ollama service is running.
- Verify the configured URL.
- Ensure the requested model has been downloaded.

### Module Not Found

Install the required dependencies:

```powershell
python -m pip install --upgrade openai anthropic google-genai requests python-dotenv
```

### Only Manual Markers Are Returned

The AI provider may have failed or returned an invalid JSON response. SCANNAI can still return the manual markers.

## Responsible Use

SCANNAI is intended for authorized security testing and scanner validation.

- Use the tool only against systems you own or have explicit permission to test.
- Do not use the tool for unauthorized scanning.
- Treat API keys and configuration files as sensitive information.
- Review the generated markers before using them in a testing environment.

## Disclaimer

SCANNAI is a security testing utility focused on safe, non-executable markers. The `AUTHORIZED` flag is an internal script setting and does not establish authorization to test a target system.

The user is responsible for ensuring that all testing activities comply with applicable laws, policies, and permissions.
