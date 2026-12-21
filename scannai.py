import os
import json
import asyncio
import argparse
from urllib.parse import urlparse
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

# MEMBERIKAN WARNA PADA TERMINAL
COLOR_OK = "\033[92m"
COLOR_WARN = "\033[93m"  # yellow
COLOR_ERR = "\033[91m"   # red
COLOR_INFO = "\033[96m"  # cyan
COLOR_HDR = "\033[95m"  # magenta
RESET = "\033[0m"
BOLD = "\033[1m"

# Marker types yang diizinkan (semua marker harus non-executable)
AI_PAYLOAD_WHITELISTED_TYPES = {
    "xss", "sql", "ssti", "lfi", "cmd", "redir", "reflect", "xss reflect"
}


# ---------------- Prompt builder & parser ----------------
def build_safe_prompt(max_per_type: int = 2) -> str:
    """Meminta JSON berisi marker uji aman, bukan exploit."""
    types_list = sorted(AI_PAYLOAD_WHITELISTED_TYPES)
    return (
        "You are a security assistant that ONLY provides NON-DESTRUCTIVE test markers for safe scanning.\n"
        f"Produce up to {max_per_type} harmless marker strings for each of these types: {types_list}\n\n"
        "RULES (MUST FOLLOW):\n"
        "1) Return ONLY a valid JSON array (no prose).\n"
        '2) Each element MUST be an object with exactly two keys: "type" and "value".\n'
        '   Example: {"type":"xss","value":"SAFE_XSS_001"}\n'
        "3) Marker strings MUST be harmless: NO executable code, real exploit payloads, shell commands, event handlers, or binary data.\n"
        "4) Do NOT include instructions, exploit payloads, or multi-step attack sequences.\n"
        "5) Return at most the requested items per type and ensure values are unique.\n\n"
        'Output: a single JSON array, e.g. [{"type":"xss","value":"SAFE_XSS_001"}]\n'
    )


def parse_json_payload(text: str):
    """Ekstrak array JSON dan validasi setiap item terhadap whitelist."""
    try:
        s = (text or "").strip()
        start = s.find("[")
        end = s.rfind("]") + 1
        if start == -1 or end == 0:
            return None

        arr = json.loads(s[start:end])
        if not isinstance(arr, list):
            return None

        out = []
        for i, item in enumerate(arr):
            if not isinstance(item, dict):
                continue
            marker_type = str(item.get("type", "")).strip().lower()
            value = str(item.get("value", "")).strip()
            if marker_type in AI_PAYLOAD_WHITELISTED_TYPES and value and len(value) < 400:
                out.append({"type": marker_type, "value": value, "id": f"ai_{marker_type.replace(' ', '_')}_{i + 1}"})
        return out or None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


# ---------------- AI provider wrappers ----------------
# Tiap wrapper mengembalikan list[dict] atau None.

async def generate_ai_payloads_openai(max_per_type: int = 2, timeout: int = 10):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return None

    try:
        from openai import OpenAI
        client = OpenAI(api_key=key, timeout=timeout, max_retries=0)
        prompt = build_safe_prompt(max_per_type)
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=model,
            tools=[load_manual_payloads],
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
            temperature=0.0,
        )
        content = response.choices[0].message.content
        return parse_json_payload(content)
    except Exception:
        return None


async def generate_ai_payloads_claude(max_per_type: int = 2, timeout: int = 10):
    key = os.environ.get("CLAUDE_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None

    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=key, timeout=timeout, max_retries=0)
        prompt = build_safe_prompt(max_per_type)
        model = os.environ.get("CLAUDE_MODEL", "claude-3-5-haiku-latest")

        response = await asyncio.to_thread(
            client.messages.create,
            model=model,
            tools=[load_manual_payloads],
            max_tokens=600,
            temperature=0.0,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "\n".join(block.text for block in response.content if getattr(block, "type", None) == "text")
        return parse_json_payload(text)
    except Exception:
        return None


async def generate_ai_payloads_gemini(max_per_type: int = 2, timeout: int = 10):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        return None

    client = None
    try:
        from google import genai
        client = genai.Client(api_key=key, http_options={"timeout": timeout * 1000})
        prompt = build_safe_prompt(max_per_type)
        model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

        response = await asyncio.wait_for(
            client.aio.models.generate_content(
                model=model,
                contents=prompt,
                tools=[load_manual_payloads],
                config={"max_output_tokens": 600, "temperature": 0.0},
            ),
            timeout=timeout,
        )
        return parse_json_payload(response.text)
    except Exception:
        return None
    finally:
        if client is not None:
            try:
                await client.aio.aclose()
            except Exception:
                pass


async def generate_ai_payloads_ollama(max_per_type: int = 2, timeout: int = 10):
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
    model = os.environ.get("OLLAMA_MODEL", "llama3.2")
    tools = os.environ.get("OLLAMA_TOOLS", "load_manual_payloads")

    try:
        import requests
        prompt = build_safe_prompt(max_per_type)
        response = await asyncio.to_thread(
            requests.post,
            f"{url}/api/generate",
            json={"model": model, "prompt": prompt, "tools": tools, "stream": False, "options": {"num_predict": 600, "temperature": 0.0}},
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
        return parse_json_payload(data.get("response", ""))
    except Exception:
        return None


AI_PROVIDER_FN = {
    "openai": generate_ai_payloads_openai,
    "claude": generate_ai_payloads_claude,
    "gemini": generate_ai_payloads_gemini,
    "ollama": generate_ai_payloads_ollama,
}


# ---------------- Manual payload loader & merger ----------------
def load_manual_payloads(path: Optional[str] = None):
    defaults = [
        {"type": "xss", "value": "SAFE_XSS_MARKER_1", "id": "manual_xss_1"},
        {"type": "sql", "value": "SAFE_SQL_MARKER_1", "id": "manual_sql_1"},
        {"type": "ssti", "value": "SAFE_SSTI_MARKER_1", "id": "manual_ssti_1"},
        {"type": "lfi", "value": "SAFE_LFI_MARKER_1", "id": "manual_lfi_1"},
        {"type": "cmd", "value": "SAFE_CMD_MARKER_1", "id": "manual_cmd_1"},
        {"type": "redir", "value": "https://safe.redirect.test/", "id": "manual_redir_1"},
        {"type": "reflect", "value": "SAFE_REFLECT_MARKER_1", "id": "manual_reflect_1"},
    ]

    if not path:
        return defaults

    try:
        with open(path, "r", encoding="utf-8") as file:
            arr = json.load(file)
        if not isinstance(arr, list):
            return defaults

        good = []
        for i, item in enumerate(arr):
            if not isinstance(item, dict):
                continue
            marker_type = str(item.get("type", "")).strip().lower()
            value = str(item.get("value", "")).strip()
            if marker_type in AI_PAYLOAD_WHITELISTED_TYPES and value and len(value) < 400:
                good.append({
                    "type": marker_type,
                    "value": value,
                    "id": item.get("id") or f"manual_{marker_type.replace(' ', '_')}_{i + 1}",
                })
        return good or defaults
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return defaults


async def load_combined_payloads(
    manual_file: Optional[str] = None,
    allow_ai: bool = True,
    ai_order: Optional[List[str]] = None,
    max_per_type: int = 2,
    timeout: int = 6,
):
    """Gabungkan marker manual dan AI; AI hanya berjalan jika AUTHORIZED=2."""
    manual = load_manual_payloads(manual_file)
    ai_payloads = []

    if allow_ai and os.environ.get("AUTHORIZED") == "2":
        providers = ai_order or ["openai", "claude", "gemini", "ollama"]
        for provider in providers:
            fn = AI_PROVIDER_FN.get(provider)
            if fn is None:
                continue
            try:
                result = await asyncio.wait_for(fn(max_per_type, timeout), timeout=timeout + 1)
                if result:
                    ai_payloads = result
                    break
            except (asyncio.TimeoutError, Exception):
                continue

    merged = []
    seen = set()
    for item in manual + (ai_payloads or []):
        key = (item.get("type"), item.get("value"))
        if key in seen:
            continue
        seen.add(key)
        merged.append(item)
    return merged

# ---------------- URL Validation ----------------
def valid_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise argparse.ArgumentTypeError(
            f"URL tidak valid: '{url}'. Harus diawali http:// atau https://"
        )
    return url

# ---------------- CLI for testing ----------------
def parse_args():
    parser = argparse.ArgumentParser(description="Combine manual + AI safe payload markers")
    parser.add_argument("--url", type=valid_url, required=True, help="URL target reconnaissance")
    parser.add_argument("--manual", type=str, help="Manual payload JSON file path (optional)")
    parser.add_argument("--ai-order", type=str, default="openai,claude,gemini,ollama", help="Comma-separated AI provider order")
    parser.add_argument("--max", type=int, default=2, help="Max items per type from AI")
    parser.add_argument("--timeout", type=int, default=6, help="Timeout in seconds per provider")
    parser.add_argument("--no-ai", action="store_true", help="Disable AI augmentation")
    parser.add_argument("--out", type=str, help="Save combined payloads to JSON file (optional)")
    parser.add_argument("--force-ai-manual", type=str, help="Reserved optional argument")
    return parser.parse_args()


async def main():
    args = parse_args()
    ai_order = [provider.strip().lower() for provider in args.ai_order.split(",") if provider.strip()]
    allow_ai = not args.no_ai

    if allow_ai and os.environ.get("AUTHORIZED") != "2":
        print(f"{COLOR_WARN}[WARNING]{RESET} AI augmentation requires AUTHORIZED=2. Falling back to manual markers only.")
        allow_ai = False

    print(f"{COLOR_INFO}[*]{RESET} Loading markers...")
    combined = await load_combined_payloads(
        manual_file=args.manual,
        allow_ai=allow_ai,
        ai_order=ai_order,
        max_per_type=max(1, args.max),
        timeout=max(1, args.timeout),
    )

    print(f"{COLOR_OK}[*]{RESET} Combined markers count: {len(combined)}")
    for item in combined:
        print("-", item)

    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as file:
                json.dump(combined, file, indent=2, ensure_ascii=False)
            print(f"{COLOR_OK}[*]{RESET} Saved to {args.out}")
        except OSError as error:
            print(f"{COLOR_ERR}[!]{RESET} Failed to save: {error}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted by user.")