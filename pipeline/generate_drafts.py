#!/usr/bin/env python3
"""Generate festival / tourism blog + newsletter drafts into pipeline/drafts/*.json.

Uses Gemini when GEMINI_API_KEY is set (environment or GitHub Actions secret). Without a key,
or if the API call fails, it writes a clearly-marked *template* draft that publish_drafts.py
will NOT auto-publish (so generic text never goes live by accident).

Usage:
  python3 pipeline/generate_drafts.py                  # events for (current month + lead_months)
  python3 pipeline/generate_drafts.py --month 10       # events for a specific target month
  python3 pipeline/generate_drafts.py --force          # regenerate even if already drafted/published
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gemini_client  # noqa: E402

CALENDAR_PATH = ROOT / "pipeline" / "calendar.json"
DRAFTS_DIR = ROOT / "pipeline" / "drafts"
PUBLISHED_DIR = ROOT / "pipeline" / "published"

SYSTEM = """You write marketing content for Technovyn Innovations (operated by Cherryzenix Innovations Pvt. Ltd.),
a hospitality technology brand: contactless check-in, self-service kiosks, passport/ID scanning,
cloud PMS and booking engine, digital room keys, and an operations tracker.
Audience: hotel and resort owners and managers in India, the UAE and Saudi Arabia.
Rules: practical, warm, professional tone. No invented statistics, customer names, awards or prices.
Do not make religious or cultural claims beyond naming the occasion respectfully.
Reply with ONE JSON object only."""

PROMPT = """Write a blog post and a newsletter for this occasion.

Occasion: {event}
Region: {region}
Target month: {month_name} {year}
Angle: {topic}

Return JSON with exactly these keys:
- "title": blog headline (max 90 chars)
- "summary": one-sentence blog summary (max 200 chars)
- "body": array of 4-6 paragraphs (plain text, no markdown), 350-500 words total, tying the occasion to practical front-desk, check-in, housekeeping and guest-experience tips, and mentioning relevant Technovyn products naturally
- "newsletter": object with "subject" (max 70 chars), "preview" (max 120 chars) and "body" (array of 2-3 short paragraphs ending with an invitation to book a demo)"""


def target_month(base, lead):
    m = base.month - 1 + lead
    return base.year + m // 12, m % 12 + 1


def event_month(ev, year):
    if ev.get("months_by_year"):
        return ev["months_by_year"].get(str(year))
    return ev.get("month")


def template_draft(ev, month_name, year):
    return {
        "title": f"{ev['event']}: {ev['topic']}",
        "summary": f"How hospitality teams can prepare for {ev['event']} with faster, smoother guest arrivals.",
        "body": [
            f"{ev['event']} brings a surge of arrivals for properties across {ev['region']}. {ev['topic']} is the focus for {month_name} {year}.",
            "Automating pre-arrival details, document verification and self-service check-in cuts front-desk wait times before guests reach the lobby.",
        ],
        "newsletter": {
            "subject": f"Get ready for {ev['event']}",
            "preview": "Faster arrivals and smoother room readiness.",
            "body": [f"Prepare for {ev['event']} with connected hospitality workflows from Technovyn Innovations.",
                     "Book a live demo to see it in action."],
        },
    }


def clean_str(v, limit):
    return re.sub(r"\s+", " ", str(v)).strip()[:limit]


def validate(d):
    body = [clean_str(p, 2000) for p in d.get("body", []) if str(p).strip()]
    nl = d.get("newsletter", {})
    nl_body = [clean_str(p, 1000) for p in nl.get("body", []) if str(p).strip()]
    if not d.get("title") or len(body) < 2 or not nl.get("subject") or not nl_body:
        raise ValueError("Gemini reply is missing required fields")
    return {
        "title": clean_str(d["title"], 120), "summary": clean_str(d.get("summary", ""), 240), "body": body,
        "newsletter": {"subject": clean_str(nl["subject"], 90), "preview": clean_str(nl.get("preview", ""), 160), "body": nl_body},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="Target month (01-12) instead of current month + lead_months")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    cal = json.loads(CALENDAR_PATH.read_text(encoding="utf-8"))
    today = date.today()
    year, month = target_month(today, int(cal.get("lead_months", 1)))
    if args.month:
        month = int(args.month)
        year = today.year if month >= today.month else today.year + 1
    mm = f"{month:02d}"
    month_name = date(year, month, 1).strftime("%B")

    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    PUBLISHED_DIR.mkdir(parents=True, exist_ok=True)
    events = [e for e in cal["events"] if event_month(e, year) == mm]
    if not events:
        print(f"No calendar events for {month_name} {year}. Nothing to draft.")
        return 0

    use_ai = gemini_client.has_key()
    if not use_ai:
        print("GEMINI_API_KEY not set: writing template drafts (they will not be auto-published).")

    for ev in events:
        post_id = f"{year}-{mm}-{ev['id']}"
        draft_path = DRAFTS_DIR / f"{post_id}.json"
        if not args.force and (draft_path.exists() or (PUBLISHED_DIR / f"{post_id}.json").exists()):
            print(f"Skipping {post_id}: already drafted/published (use --force to redo).")
            continue
        source, content = "template", None
        if use_ai:
            try:
                prompt = PROMPT.format(event=ev["event"], region=ev["region"], month_name=month_name, year=year, topic=ev["topic"])
                content = validate(gemini_client.generate_json(prompt, system=SYSTEM))
                source = "gemini"
            except Exception as exc:
                print(f"Gemini failed for {post_id} ({exc}); falling back to template.")
        if content is None:
            content = template_draft(ev, month_name, year)
        record = {"id": post_id, "event": ev["event"], "region": ev["region"], "month": mm, "year": year,
                  "date": today.isoformat(), "source": source, **content}
        draft_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Created {source} draft: {draft_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
