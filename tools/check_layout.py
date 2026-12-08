#!/usr/bin/env python3
"""Repository and site health check. Prints "Layout OK" and exits 0 when everything passes, otherwise lists problems and exits 1.

    python3 tools/check_layout.py

Checks (standard library only):
  1. Flat root layout: index.html, build.py, publish_drafts.py, netlify.toml, assets/, pipeline/, tools/, prompts/ and .github/workflows/ sit directly
     in the repository root (no wrapper folder, no zip left inside the repo).
  2. Every page listed in build.py exists, and every local href/src/srcset/data-next/CSS url() resolves to a real file (and #anchors to a real id).
  3. Instagram and X links on every page are valid https account URLs, open in a new tab with rel="noopener noreferrer", and match site-data.json.
  4. Prompts referenced by the scripts exist; Python files compile; workflows only call scripts that exist.
  5. No API key is hardcoded anywhere, and GEMINI_API_KEY is only ever read from the environment.
  6. No leftover draft banners or placeholder copy in the pages.
"""
import json
import py_compile
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
errors, notes = [], []
err = errors.append

REQUIRED_FILES = ["index.html", "404.html", "build.py", "publish_drafts.py", "netlify.toml", "README.md", "robots.txt", "assets/js/site-data.json",
                  "pipeline/generate_drafts.py", "pipeline/publish_drafts.py", "pipeline/calendar.json", "tools/llm.py", "tools/gemini_client.py",
                  "tools/check_layout.py", "tools/apply_update.py"]
REQUIRED_DIRS = ["assets", "assets/css", "assets/js", "assets/images", "pipeline", "tools", "prompts", ".github/workflows"]
REQUIRED_PROMPTS = ["blog-system", "blog-user", "newsletter-intro-user", "product-update-system"]
HANDLE = {"instagram.com": r"[A-Za-z0-9._]{1,30}", "x.com": r"[A-Za-z0-9_]{1,15}"}
LEFTOVERS = re.compile(r"lorem ipsum|\bTODO\b|\bTBD\b|draft copy|coming soon|\[city\]|\{\{|\}\}|undefined|NaN</", re.I)
KEY_PATTERNS = [(re.compile(r"AIza[0-9A-Za-z_\-]{30,}"), "Google API key"), (re.compile(r"sk-ant-[0-9A-Za-z_\-]{20,}"), "Anthropic key"),
                (re.compile(r"sk-[0-9A-Za-z]{32,}"), "secret key"),
                (re.compile(r"""(GEMINI|ANTHROPIC)_API_KEY["']?\s*[:=]\s*["'][^"'$\s{][^"']{8,}["']""", re.I), "hardcoded key assignment")]


# ---------- 1. layout ----------
for f in REQUIRED_FILES:
    if not (ROOT / f).is_file():
        err(f"Missing file at the repo root layout: {f}")
for d in REQUIRED_DIRS:
    if not (ROOT / d).is_dir():
        err(f"Missing folder: {d}/")
if not list((ROOT / ".github/workflows").glob("*.yml")):
    err("No workflow files in .github/workflows/")
for child in ROOT.iterdir():  # wrapper-folder / stray-archive detection
    if child.name.startswith(".git") and child.name != ".github" and child.name != ".gitignore" and child.name != ".gitkeep":
        continue
    if child.is_dir() and (child / "index.html").is_file() and child.name != "assets":
        err(f"Wrapper folder suspected: {child.name}/index.html. Everything must sit directly in the repo root.")
    if child.is_file() and child.suffix.lower() in (".zip", ".rar", ".7z"):
        err(f"Archive inside the repo: {child.name}. Upload the extracted files, not the zip.")

# ---------- data ----------
try:
    DATA = json.loads((ROOT / "assets/js/site-data.json").read_text(encoding="utf-8"))
except Exception as ex:
    sys.exit(f"Cannot read assets/js/site-data.json: {ex}")
build_src = (ROOT / "build.py").read_text(encoding="utf-8") if (ROOT / "build.py").is_file() else ""
m = re.search(r"ORDER = \[(.*?)\]", build_src, re.S)
slugs = re.findall(r'"([a-z0-9\-]+)"', m.group(1)) if m else []
expected_pages = [("index" if s == "index" else s) + ".html" for s in slugs] + ["404.html"] + [f"{a['slug']}.html" for a in DATA["pages"]["blog"]["articles"]]
for pg in expected_pages:
    if not (ROOT / pg).is_file():
        err(f"Page not generated: {pg} (run python3 build.py)")
if len(slugs) != 20:
    err(f"Expected 20 page routes in build.py ORDER, found {len(slugs)}")

# ---------- 2. links and assets ----------
ids_cache = {}


class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids, self.socials, self.text = [], set(), [], []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag in ("script", "style"):
            self._skip += 1
        for k in ("href", "src", "poster", "data-src"):
            if a.get(k):
                self.refs.append((tag, k, a[k]))
        if a.get("srcset"):
            self.refs += [(tag, "srcset", c.strip().split()[0]) for c in a["srcset"].split(",") if c.strip()]
        if a.get("data-next"):  # image fallback chain: "url|url"
            self.refs += [(tag, "data-next", c) for c in a["data-next"].split("|") if c]
        if tag == "form" and a.get("action"):
            self.refs.append((tag, "action", a["action"]))
        if tag == "a" and a.get("href"):
            host = (urlsplit(a["href"]).hostname or "").lower().removeprefix("www.")
            if host in ("instagram.com", "x.com", "twitter.com"):
                self.socials.append(a)

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.text.append(data)


def scan(path):
    if path not in ids_cache:
        sc = Scan()
        sc.feed(path.read_text(encoding="utf-8"))
        ids_cache[path] = sc
    return ids_cache[path]


def local_target(base, ref):
    """Return (file Path or None for non-local, fragment)."""
    ref = ref.strip()
    if not ref or ref.startswith(("http://", "https://", "//", "mailto:", "tel:", "data:", "javascript:", "sms:", "whatsapp:")):
        return None, ""
    u = urlsplit(ref)
    p = unquote(u.path)
    if not p:
        return base, u.fragment
    return (base.parent / p).resolve() if not p.startswith("/") else (ROOT / p.lstrip("/")).resolve(), u.fragment


html_files = sorted(ROOT.glob("*.html"))
for f in html_files:
    sc = scan(f)
    for tag, attr, ref in sc.refs:
        if ref.startswith("//"):
            err(f"{f.name}: protocol-relative URL {ref}")
            continue
        if ref.startswith("http://"):
            err(f"{f.name}: insecure http:// reference {ref}")
        target, frag = local_target(f, ref)
        if target is None:
            continue
        try:
            target.relative_to(ROOT)
        except ValueError:
            err(f"{f.name}: reference leaves the repository: {ref}")
            continue
        if not target.exists():
            err(f"{f.name}: broken {attr} -> {ref}")
            continue
        if frag and target.suffix == ".html" and frag not in ("top",) and frag not in scan(target).ids:
            err(f"{f.name}: anchor #{frag} not found in {target.name}")
    vis = " ".join(sc.text)
    hit = LEFTOVERS.search(vis)
    if hit:
        err(f"{f.name}: leftover placeholder text: {hit.group(0)!r}")

for css in sorted((ROOT / "assets/css").glob("*.css")):
    for ref in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css.read_text(encoding="utf-8")):
        if ref.startswith(("data:", "http", "#")):
            continue
        if not (css.parent / unquote(urlsplit(ref).path)).resolve().exists():
            err(f"{css.relative_to(ROOT)}: broken url({ref})")
for js in sorted((ROOT / "assets/js").glob("*.js")):
    for ref in re.findall(r"""["'](\./assets/[^"']+?\.(?:png|jpe?g|svg|webp|ico|json|css|js))["']""", js.read_text(encoding="utf-8")):
        if not (ROOT / ref[2:]).exists():
            err(f"{js.relative_to(ROOT)}: references missing file {ref}")

# local images named in site-data.json (src/fallback/logo files) must exist; `remote` URLs are external by design
def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str) and k in ("src", "fallback", "logo", "logoDark", "logoMark", "ogImage", "favicon") and v.startswith("./"):
                if k == "src" and "/images/site/" in v:
                    continue  # optional local copies created by tools/fetch_images.py; the page falls back to remote / illustration
                if not (ROOT / v[2:]).exists():
                    err(f"site-data.json {path}.{k}: missing file {v}")
            walk(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, f"{path}[{i}]")
walk(DATA)

# ---------- 3. X and Instagram ----------
want = {s["name"].strip().lower(): s["url"] for s in DATA["contact"]["social"]}
for name, host in (("instagram", "instagram.com"), ("x", "x.com")):
    u = want.get(name, "")
    parts = urlsplit(u)
    segs = [s for s in parts.path.split("/") if s]
    if parts.scheme != "https" or (parts.hostname or "").removeprefix("www.") != host or not segs or not re.fullmatch(HANDLE[host], segs[0]):
        err(f"site-data.json contact.social {name}: not a valid https account URL ({u!r})")
total = 0
for f in html_files:
    found = scan(f).socials
    total += len(found)
    kinds = set()
    for a in found:
        href = a["href"]
        host = (urlsplit(href).hostname or "").lower().removeprefix("www.")
        kinds.add("x" if host in ("x.com", "twitter.com") else "instagram")
        if host == "twitter.com":
            err(f"{f.name}: old twitter.com link {href}")
        if a.get("target") != "_blank" or "noopener" not in (a.get("rel") or ""):
            err(f"{f.name}: {href} needs target=\"_blank\" rel=\"noopener noreferrer\"")
        if href not in want.values():
            err(f"{f.name}: {href} differs from site-data.json (run python3 build.py)")
    if f.name != "404.html" and kinds != {"x", "instagram"}:
        err(f"{f.name}: footer is missing the {'X' if 'x' not in kinds else 'Instagram'} link")
notes.append(f"{total} X/Instagram links checked on {len(html_files)} pages")

# ---------- 4. prompts, python, workflows ----------
for pr in REQUIRED_PROMPTS:
    f = ROOT / "prompts" / f"{pr}.md"
    if not f.is_file() or len(f.read_text(encoding="utf-8").strip()) < 200:
        err(f"Prompt missing or empty: prompts/{pr}.md")
for py in sorted(ROOT.rglob("*.py")):
    if ".git" in py.parts or "__pycache__" in py.parts:
        continue
    try:
        py_compile.compile(str(py), cfile=str(Path("/tmp") / f"chk_{py.stem}.pyc"), doraise=True)
    except py_compile.PyCompileError as ex:
        err(f"Python syntax error in {py.relative_to(ROOT)}: {ex.msg.strip().splitlines()[-1]}")
for wf in sorted((ROOT / ".github/workflows").glob("*.yml")):
    for script in re.findall(r"python3 ((?:[\w\-]+/)*[\w\-]+\.py)", wf.read_text(encoding="utf-8")):
        if not (ROOT / script).is_file():
            err(f"{wf.name}: runs {script}, which does not exist")

# ---------- 5. secrets ----------
for f in sorted(ROOT.rglob("*")):
    if not f.is_file() or ".git" in f.parts or f.suffix.lower() not in (".py", ".yml", ".yaml", ".json", ".md", ".html", ".js", ".toml", ".txt", ".css"):
        continue
    text = f.read_text(encoding="utf-8", errors="ignore")
    for rx, label in KEY_PATTERNS:
        if rx.search(text):
            err(f"{f.relative_to(ROOT)}: looks like a {label}. Remove it and use the environment variable.")
gc = (ROOT / "tools/gemini_client.py").read_text(encoding="utf-8") if (ROOT / "tools/gemini_client.py").is_file() else ""
if 'os.environ.get("GEMINI_API_KEY")' not in gc:
    err("tools/gemini_client.py must read GEMINI_API_KEY from os.environ")

if errors:
    print(f"Layout check FAILED ({len(errors)} problem{'s' if len(errors) != 1 else ''}):")
    for x in errors:
        print(" -", x)
    sys.exit(1)
print("Layout OK")
for n in notes:
    print("  " + n)
