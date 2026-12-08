<!-- User prompt for pipeline/generate_drafts.py blog drafts. -->
Write a practical, informative blog article for hotel teams about maintaining a calm and seamless front desk handover between shifts.

Topic: Calm front desk handover between shifts
City: {city}, {country}
Type: {kind}
Typical guests: {guest_mix}
Month the article is published: {month_name}

Return JSON in exactly this shape:
{"intro": "...", "sections": [{"t": "...", "b": "..."}]}

Requirements:
- "intro": exactly two sentences. Sentence one explains why a clear front desk handover matters for guest experience and hotel operations. Sentence two introduces what the article covers.
- "sections": exactly 6 items. "t" is a heading of at most 8 words in sentence case, with no trailing full stop. "b" contains 2 or 3 sentences of concrete, practical advice.

Cover these topics, one per section, in this order:

(1) Shift handover preparation: Explain how outgoing staff can prepare a concise handover before the incoming team takes over.

(2) Sharing guest information: Explain how to communicate arrivals, departures, early check-ins, late checkouts, special requests and important guest preferences without losing essential details.

(3) Handling pending tasks: Explain how to document unresolved guest requests, maintenance issues, payment queries and follow-ups, including who is responsible for the next action.

(4) Keeping room status accurate: Explain how front desk and housekeeping can stay aligned on room readiness, cleaning progress, maintenance blocks and room changes.

(5) Using hotel systems effectively: Explain how the PMS can act as a shared source of operational information and how approved digital tools can reduce repetitive communication.

(6) Creating a calm handover routine: Explain how to conduct a short, structured face-to-face handover, clarify urgent matters and allow incoming staff to ask questions before the outgoing team leaves.

Additional requirements:
- Name a Technovyn product at most once per section, and only where it fits naturally.
- Do not write an advertisement or end with a sales line.
- Focus on realistic hotel front desk situations and actionable advice.
- Keep the language professional, natural, reassuring and easy for hotel staff to understand.
- Avoid generic motivational statements and exaggerated marketing claims.
- Do not invent hotel policies, software capabilities or operational guarantees.
- No digits, numerical figures, dates or unsupported claims.
- Return valid JSON only, without Markdown fences or explanations.
