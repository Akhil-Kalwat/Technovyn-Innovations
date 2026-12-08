#!/usr/bin/env python3
"""Tourism / festival content pipeline. Writes drafts; publish_drafts.py decides (draft vs auto mode) what goes live.

    python3 pipeline/generate_drafts.py                 # drafts for next month
    python3 pipeline/generate_drafts.py --month 2027-01 # a specific month

Writes into pipeline/drafts/:
  * blog-<event>-<yyyy-mm>.json   one blog draft per matching event in pipeline/calendar.json (status: "draft")
  * newsletter-<yyyy-mm>.html/.txt  a ready-to-paste monthly newsletter

Review and edit a draft, set "status": "approved", then run  python3 pipeline/publish_drafts.py
Only generic, verifiable operations advice is generated. Add real dates, venues and numbers yourself after checking official sources.
"""
import argparse, datetime as dt, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))
import llm  # noqa: E402
CAL = json.loads((HERE / "calendar.json").read_text(encoding="utf-8"))["events"]
SITE = (json.loads((HERE.parent / "assets/js/site-data.json").read_text(encoding="utf-8"))["brand"].get("siteUrl") or ".").rstrip("/")
DRAFTS = HERE / "drafts"
DRAFTS.mkdir(exist_ok=True)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def slugify(s):
    return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-").replace("--", "-")


def blog(ev, year, month):
    when = f"{MONTHS[month - 1]} {year}"
    t, city, mix = ev["name"], ev["city"], ev["guestMix"]
    return {
        "status": "draft", "slug": f"blog-{slugify(t)}-{slugify(city)}-{year}-{month:02d}", "category": "Tourism & Festivals", "date": when,
        "title": f"Front-desk readiness for {t} in {city}",
        "description": f"A practical operations checklist for hotels in {city} ahead of {t}: pre-arrival data, self check-in, digital keys and guest messaging.",
        "intro": f"{t} brings {mix} to {city}. Here is how hotel teams can keep arrivals calm while demand is high.",
        "confirm": "CONFIRM official dates, venues and visitor expectations before publishing." if ev.get("confirm") else "",
        "sections": [
            {"t": "Expect arrivals to bunch up", "b": f"Events like {t} tend to concentrate check-ins into a few hours. Look at last year's arrival times, then decide how many guests can complete registration before they reach the desk."},
            {"t": "Move the paperwork before arrival", "b": "Send an online pre-check-in link a few days ahead so guests can confirm details, upload ID and sign the registration card. The desk then handles exceptions, not forms."},
            {"t": "Offer a second lane at the lobby", "b": "A self check-in kiosk or a guest-phone flow gives a second lane for guests whose details are already complete, while staff stay free for welcome and special requests."},
            {"t": "Let access follow the stay", "b": "A passcode or app key that is issued when check-in completes and ends at checkout removes key hand-offs, which are the slowest part of a busy afternoon."},
            {"t": "Answer the same questions once", "b": f"Guests in {city} will ask about transport, nearby events and late check-out. An AI concierge fed with your own approved content can answer routine questions and route the rest to the right team."},
            {"t": "Keep the PMS the source of truth", "b": "Make sure check-in status flows back to your PMS so housekeeping and the front desk see the same picture."},
        ],
    }


# Prompts live in prompts/ (blog-system.md, blog-user.md, newsletter-intro-user.md). GEMINI_API_KEY is read from the environment only.
BANNED = re.compile(r"guarantee|revolution|world-class|best-in-class|cutting-edge|game-chang|\biso\b|gdpr|pdpl|certified|\bsar\b|\baed\b|\binr\b|\brs\.?\s|https?:|www\.|\btbd\b|\[|\]|<|>|\*|#", re.I)


def valid(out):
    """Reject AI output that is malformed, too long/short, or contains digits (dates, figures), currency, links, markup or hype claims."""
    try:
        secs = out["sections"]
        ok = (isinstance(out["intro"], str) and 4 <= len(secs) <= 7 and all(isinstance(x.get("t"), str) and isinstance(x.get("b"), str) for x in secs)
              and all(3 <= len(x["t"]) <= 90 and 40 <= len(x["b"]) <= 600 for x in secs))
        text = out["intro"] + " " + " ".join(x["t"] + " " + x["b"] for x in secs)
        return ok and 60 <= len(out["intro"]) <= 500 and len(text) < 6000 and not re.search(r"\d|[%$\u20b9\u20ac\u00a3!]|[\U0001F300-\U0001FAFF\u2600-\u27BF]", text) and not BANNED.search(text)
    except Exception:
        return False


def ai_enrich(d, ev, year, month):
    """If GEMINI_API_KEY (or ANTHROPIC_API_KEY) is set in the environment, rewrite intro + sections with the LLM. Any failure keeps the template draft."""
    if not llm.provider():
        return d
    system = llm.load_prompt("blog-system")
    prompt = llm.load_prompt("blog-user", event=ev["name"], city=ev["city"], country=ev.get("country", ""), guest_mix=ev.get("guestMix", "hotel guests"),
                             kind=ev.get("kind", "event"), month_name=MONTHS[month - 1])
    out = llm.complete_json(system, prompt, 2500)
    if out and valid(out):
        d["intro"], d["sections"] = out["intro"].strip(), [{"t": x["t"].strip().rstrip("."), "b": x["b"].strip()} for x in out["sections"]]
        d["aiGenerated"] = True
    else:
        print(f"AI draft rejected or unavailable for {ev['name']}; keeping the template draft.")
    return d


def newsletter_intro(items, year, month):
    default = "What is happening in Pune, Dubai and Riyadh this month, and how to keep the front desk calm."
    if not items or not llm.provider():
        return default
    names = "; ".join(f"{i['city']}: {i['name']}" for i in items)
    out = llm.complete_json(llm.load_prompt("blog-system"), llm.load_prompt("newsletter-intro-user", month_name=MONTHS[month - 1], events=names), 400)
    t = out.get("intro") if isinstance(out, dict) else None
    return t.strip() if isinstance(t, str) and 40 <= len(t) <= 400 and not re.search(r"\d|[%$\u20b9!]", t) and not BANNED.search(t) else default


def newsletter(items, year, month):
    when = f"{MONTHS[month - 1]} {year}"
    intro = newsletter_intro(items, year, month)
    rows = "".join(f'<li><strong>{e["city"]}: {e["name"]}</strong><br><span>{e["guestMix"]}</span></li>' for e in items) or "<li>No calendar events this month. Add some in pipeline/calendar.json.</li>"
    html = f"""<!doctype html><meta charset="utf-8"><title>Technovyn Innovations newsletter, {when}</title>
<div style="max-width:620px;margin:auto;font-family:Arial,sans-serif;color:#0A1D38">
<h1 style="font-size:26px">Hospitality in {when}</h1>
<p>{intro}</p>
<ul>{rows}</ul>
<p><a href="{SITE}/blog.html">Read this month's articles</a> &middot; <a href="{SITE}/contact.html?type=demo">Book a Live Demo</a></p>
<p style="font-size:12px;color:#5B6E89">&copy; 2026 Technovyn Innovations. All rights reserved. Technovyn Innovations is a brand operated by Cherryzenix Innovations Pvt. Ltd.</p></div>"""
    txt = f"Hospitality in {when}\n\n{intro}\n\n" + "\n".join(f"- {e['city']}: {e['name']} ({e['guestMix']})" for e in items) + "\n\nBook a Live Demo: contact.html?type=demo\n"
    return html, txt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="YYYY-MM (default: next month)")
    a = ap.parse_args()
    if a.month:
        year, month = map(int, a.month.split("-"))
    else:
        t = dt.date.today().replace(day=1) + dt.timedelta(days=32)
        year, month = t.year, t.month
    hits = [e for e in CAL if month in e["months"]]
    for ev in hits:
        d = ai_enrich(blog(ev, year, month), ev, year, month)
        (DRAFTS / f"{d['slug']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    html, txt = newsletter(hits, year, month)
    (DRAFTS / f"newsletter-{year}-{month:02d}.html").write_text(html, encoding="utf-8")
    (DRAFTS / f"newsletter-{year}-{month:02d}.txt").write_text(txt, encoding="utf-8")
    (DRAFTS / f"newsletter-{year}-{month:02d}.json").write_text(json.dumps({"subject": f"Hospitality in {MONTHS[month - 1]} {year}", "html": html, "text": txt}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(hits)} blog draft(s) + newsletter for {MONTHS[month - 1]} {year} written to {DRAFTS}")


if __name__ == "__main__":
    main()
