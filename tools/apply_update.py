#!/usr/bin/env python3
"""Prompt-driven product updates.

A) From a plain-English prompt (needs GEMINI_API_KEY or ANTHROPIC_API_KEY):
     python3 tools/apply_update.py --prompt "Kiosk now supports Arabic and Hindi screens" [--pages kiosks,ocr-verification] [--dry-run]
B) From an ops file you or any chat assistant wrote (see prompts/product-update-prompt.md):
     python3 tools/apply_update.py product-updates/2026-12-kiosk-update.json [--dry-run]

Safety: contact details, hours, social links, legal lines and brand fields cannot be changed by an update. site-data.json is backed up to
site-data.json.bak, the whole batch is validated before anything is written, and the site is rebuilt at the end.

Operations (JSON):
  {"op": "set",    "path": "pages.kiosks.intro", "value": "New intro"}
  {"op": "append", "path": "pages.kiosks.points", "value": {"t": "Title", "b": "Body"}}
  {"op": "remove", "path": "pages.kiosks.points", "match": {"t": "Title to remove"}}
  {"op": "update", "path": "pages.kiosks.points", "match": {"t": "Guided self check-in"}, "value": {"b": "New body"}}
"""
import copy, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
DATA = ROOT / "assets/js/site-data.json"
PROTECTED = ("brand", "contact", "footer", "nav", "flags", "automation", "reviews", "extraLinks")  # top-level keys an update may not touch
PRODUCT_PAGES = ["kiosks", "ocr-verification", "smart-locks", "pms-sync", "ai-concierge", "multi-property", "solutions", "integrations", "security", "deployment", "pricing", "faq"]
# The model instructions live in prompts/product-update-system.md (edit them there). GEMINI_API_KEY is read from the environment only.


def walk(doc, path):
    node = doc
    for part in path.split("."):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def apply_ops(doc, ops):
    for op in ops:
        kind, path = op.get("op"), op.get("path", "")
        if path.split(".")[0] in PROTECTED or not path:
            raise ValueError(f"Path '{path}' is protected or empty.")
        if kind == "set":
            parent, key = path.rsplit(".", 1)
            holder = walk(doc, parent)
            holder[int(key) if isinstance(holder, list) else key] = op["value"]
        elif kind == "append":
            walk(doc, path).append(op["value"])
        elif kind in ("remove", "update"):
            lst = walk(doc, path)
            hit = [x for x in lst if all(x.get(k) == v for k, v in op["match"].items())]
            if not hit:
                raise ValueError(f"No match for {op['match']} in {path}.")
            for x in hit:
                lst.remove(x) if kind == "remove" else x.update(op["value"])
        else:
            raise ValueError(f"Unknown op {kind!r}")
        print("ok", kind, path)


def ops_from_prompt(prompt, pages, doc):
    import llm
    if not llm.provider():
        sys.exit("No GEMINI_API_KEY / ANTHROPIC_API_KEY set. Export one, or write an ops file by hand (see prompts/product-update-prompt.md).")
    scope = {k: doc["pages"][k] for k in (pages or PRODUCT_PAGES) if k in doc["pages"]}
    out = llm.complete_json(llm.load_prompt("product-update-system"),
                            f"Update request: {prompt}\n\nCurrent content of the pages in scope:\n{json.dumps(scope, ensure_ascii=False)}", 4000)
    if not out:
        sys.exit("The model returned nothing usable; no changes made.")
    return out["updates"] if isinstance(out, dict) else out


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    dry = "--dry-run" in a
    doc = json.loads(DATA.read_text(encoding="utf-8"))
    if "--prompt" in a:
        pages = a[a.index("--pages") + 1].split(",") if "--pages" in a else None
        ops = ops_from_prompt(a[a.index("--prompt") + 1], pages, doc)
        (ROOT / "product-updates").mkdir(exist_ok=True)
        import datetime
        log = ROOT / "product-updates" / f"{datetime.date.today()}-prompt.json"
        log.write_text(json.dumps({"prompt": a[a.index("--prompt") + 1], "updates": ops}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("ops saved to", log)
    else:
        ops = json.loads(Path(a[0]).read_text(encoding="utf-8"))
        ops = ops["updates"] if isinstance(ops, dict) else ops
    trial = copy.deepcopy(doc)
    try:
        apply_ops(trial, ops)
    except Exception as ex:
        sys.exit(f"Rejected, nothing changed: {ex}")
    if dry:
        return print("Dry run only: valid, nothing written.")
    shutil.copy(DATA, DATA.with_suffix(".json.bak"))
    DATA.write_text(json.dumps(trial, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True)


if __name__ == "__main__":
    main()
