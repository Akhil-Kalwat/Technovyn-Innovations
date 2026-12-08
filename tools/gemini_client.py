"""Minimal Google Gemini client (standard library only).

The API key is read ONLY from the GEMINI_API_KEY environment variable (a GitHub Actions secret in CI, `export GEMINI_API_KEY=...`
locally). It is never stored in a file, never printed and never part of a URL. Optional: GEMINI_MODEL (default gemini-2.5-flash).
"""
import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-2.5-flash"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def api_key():
    """Return the key from the environment, or None. Deliberately no file or hardcoded fallback."""
    return (os.environ.get("GEMINI_API_KEY") or "").strip() or None


def available():
    return api_key() is not None


def model_name():
    return (os.environ.get("GEMINI_MODEL") or "").strip() or DEFAULT_MODEL


def _post(url, body, key, timeout=90, retries=2):
    data = json.dumps(body).encode("utf-8")
    headers = {"content-type": "application/json", "x-goog-api-key": key}  # key travels in a header, never in the URL or the logs
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(2 ** (attempt + 1))
                continue
            raise RuntimeError(f"Gemini HTTP {ex.code}") from None  # no URL/headers in the message
        except urllib.error.URLError as ex:
            if attempt < retries:
                time.sleep(2 ** (attempt + 1))
                continue
            raise RuntimeError(f"Gemini network error: {ex.reason}") from None


def generate_text(system, prompt, max_tokens=3000, temperature=0.4, json_mode=True):
    """Return the model's text, or raise RuntimeError. Raises if GEMINI_API_KEY is not set."""
    key = api_key()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set in the environment.")
    model = model_name()
    cfg = {"maxOutputTokens": max_tokens, "temperature": temperature}
    if json_mode:
        cfg["responseMimeType"] = "application/json"
    if "flash" in model:
        cfg["thinkingConfig"] = {"thinkingBudget": 0}  # thinking tokens would otherwise eat the output budget and truncate the JSON
    out = _post(ENDPOINT.format(model=model), {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": cfg}, key)
    try:
        cand = out["candidates"][0]
        if cand.get("finishReason") not in (None, "STOP"):
            raise RuntimeError(f"Gemini stopped early: {cand.get('finishReason')}")
        return "".join(p.get("text", "") for p in cand["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Gemini returned no usable candidate (blocked or empty).") from None
