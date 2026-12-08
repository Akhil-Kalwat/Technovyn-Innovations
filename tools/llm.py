"""Tiny LLM helper (standard library only) plus the prompt loader used by every AI script.

Provider is chosen from the environment (keys are NEVER hardcoded or read from files):
  GEMINI_API_KEY    -> Google Gemini through tools/gemini_client.py (default model gemini-2.5-flash, override with GEMINI_MODEL)
  ANTHROPIC_API_KEY -> Claude (fallback; override the model with ANTHROPIC_MODEL)
  LLM_PROVIDER=gemini|anthropic forces one.
complete_json() returns a parsed object, or None when no key is set or the call fails, so callers can fall back to template content.

Prompts live in prompts/*.md and are loaded with load_prompt(name, **values); {placeholders} are replaced by plain text substitution.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gemini_client  # noqa: E402

PROMPTS = Path(__file__).parent.parent / "prompts"


def load_prompt(name, **values):
    """Read prompts/<name>.md. Lines starting with '<!--' ... '-->' (single-line HTML comments) are maintainer notes and are stripped.
    Stops with a clear message if the file is missing or a {placeholder} is left unfilled."""
    f = PROMPTS / f"{name}.md"
    if not f.is_file():
        sys.exit(f"Missing prompt file {f}. It must live in prompts/ at the repository root.")
    text = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not re.fullmatch(r"\s*<!--.*-->\s*", l)).strip()
    for k, v in values.items():
        text = text.replace("{" + k + "}", str(v))
    left = re.findall(r"\{[a-z_]+\}", text)
    if left:
        sys.exit(f"Prompt {f.name} has unfilled placeholders: {', '.join(sorted(set(left)))}")
    return text


def provider():
    p = (os.environ.get("LLM_PROVIDER") or "").lower()
    if p == "gemini" and gemini_client.available():
        return "gemini"
    if p == "anthropic" and os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if p in ("gemini", "anthropic"):
        return None  # forced provider has no key
    if gemini_client.available():
        return "gemini"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return None


def _parse(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`").removeprefix("json").strip()
    return json.loads(t)


def _anthropic(system, prompt, max_tokens):
    body = {"model": os.environ.get("ANTHROPIC_MODEL") or "claude-sonnet-5-5", "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                                 {"content-type": "application/json", "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())["content"][0]["text"]
    except urllib.error.HTTPError as ex:
        raise RuntimeError(f"Anthropic HTTP {ex.code}") from None


def complete_json(system, prompt, max_tokens=3000):
    p = provider()
    try:
        if p == "gemini":
            return _parse(gemini_client.generate_text(system, prompt, max_tokens))
        if p == "anthropic":
            return _parse(_anthropic(system, prompt, max_tokens))
    except Exception as ex:  # callers fall back to templates / stop with a clear message; the message never contains a key
        print(f"LLM call failed ({p}): {ex}")
    return None
