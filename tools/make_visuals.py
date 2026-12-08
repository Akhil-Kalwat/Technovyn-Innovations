#!/usr/bin/env python3
"""Generates the original product visuals in assets/images/products/*.svg.
They are placeholders-with-polish: swap any of them for a real photo by changing `image.src` in site-data.json.
Usage: python3 tools/make_visuals.py"""
from pathlib import Path
OUT = Path(__file__).parent.parent / "assets/images/products"
OUT.mkdir(parents=True, exist_ok=True)
C, B, G, W = "#00F2FE", "#4FACFE", "#10D9A0", "#E6EEF9"
F = "font-family=\"Instrument Sans,Segoe UI,Arial,sans-serif\""

def frame(title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 750" role="img" aria-label="{title}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0E1A33"/><stop offset="1" stop-color="#070B16"/></linearGradient>
<linearGradient id="ac" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C}"/><stop offset="1" stop-color="{B}"/></linearGradient>
<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A2A4A"/><stop offset="1" stop-color="#101C36"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{C}" stop-opacity=".35"/><stop offset="1" stop-color="{C}" stop-opacity="0"/></radialGradient>
<pattern id="grid" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="{C}" stroke-opacity=".07"/></pattern>
<filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#000" flood-opacity=".5"/></filter>
</defs>
<rect width="1200" height="750" fill="url(#bg)"/><rect width="1200" height="750" fill="url(#grid)"/>
<ellipse cx="600" cy="380" rx="520" ry="300" fill="url(#glow)"/>
{body}
</svg>'''

def chip(x, y, text, color=G, w=None):
    w = w or 40 + len(text) * 9
    return f'<g transform="translate({x} {y})"><rect width="{w}" height="46" rx="23" fill="#0B1324" stroke="{color}" stroke-opacity=".6"/><circle cx="24" cy="23" r="7" fill="{color}"/><text x="42" y="29" {F} font-size="17" font-weight="600" fill="{W}">{text}</text></g>'

def txt(x, y, s, size=18, fill=W, weight=500, anchor="start", op=1):
    return f'<text x="{x}" y="{y}" {F} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" opacity="{op}">{s}</text>'

def phone(x, y, inner, w=250, h=500):
    return f'<g transform="translate({x} {y})" filter="url(#sh)"><rect width="{w}" height="{h}" rx="38" fill="#0A1222" stroke="#2B4068" stroke-width="3"/><rect x="12" y="12" width="{w-24}" height="{h-24}" rx="28" fill="url(#glass)"/><rect x="{w/2-36}" y="22" width="72" height="14" rx="7" fill="#0A1222"/>{inner}</g>'

def kiosks():
    b = '<rect x="80" y="120" width="1040" height="470" rx="18" fill="#0C1730" stroke="#1E3157"/>'
    for i in range(5): b += f'<rect x="{110+i*205}" y="150" width="180" height="330" rx="8" fill="#12203F" opacity=".7"/>'
    b += '<rect x="80" y="590" width="1040" height="90" fill="#08101F"/>'
    b += '<g filter="url(#sh)"><rect x="470" y="130" width="260" height="520" rx="26" fill="#0A1222" stroke="#2B4068" stroke-width="3"/><rect x="490" y="156" width="220" height="330" rx="14" fill="url(#glass)" stroke="'+C+'" stroke-opacity=".5"/>'
    b += txt(600, 200, "Welcome, Ms. Rao", 21, W, 700, "middle") + txt(600, 228, "Room 412 · 3 nights", 14, "#9DB0C7", 500, "middle")
    b += f'<rect x="512" y="256" width="176" height="86" rx="12" fill="#0B1324" stroke="{G}" stroke-opacity=".7"/>' + txt(600, 292, "ID verified", 18, G, 700, "middle") + txt(600, 318, "Passport · matched", 13, "#9DB0C7", 500, "middle")
    b += f'<rect x="512" y="360" width="176" height="44" rx="10" fill="url(#ac)"/>' + txt(600, 389, "Continue", 17, "#04101C", 700, "middle")
    b += f'<rect x="512" y="422" width="176" height="8" rx="4" fill="#1E3157"/><rect x="512" y="422" width="118" height="8" rx="4" fill="{C}"/>' + txt(600, 458, "Step 3 of 4", 13, "#9DB0C7", 500, "middle")
    b += f'<rect x="530" y="510" width="140" height="22" rx="6" fill="#050A14"/><rect x="545" y="516" width="110" height="5" rx="2" fill="{C}" opacity=".8"/><rect x="560" y="560" width="80" height="60" rx="8" fill="#12203F" stroke="#2B4068"/></g>'
    b += '<ellipse cx="600" cy="660" rx="200" ry="16" fill="#000" opacity=".4"/>'
    b += chip(170, 210, "Pre-arrival form done") + chip(850, 250, "Key sent to phone", C) + chip(180, 420, "Registration card signed", B, 250) + chip(860, 450, "Staff alerted: none")
    return frame("Self check-in kiosk in a hotel lobby", b)

def locks():
    b = '<rect x="120" y="90" width="330" height="580" rx="12" fill="#0C1730" stroke="#1E3157" stroke-width="2"/><rect x="150" y="120" width="270" height="520" rx="8" fill="#12203F"/>'
    b += '<circle cx="388" cy="380" r="9" fill="#9DB0C7"/>'
    b += f'<g filter="url(#sh)"><rect x="470" y="250" width="110" height="260" rx="22" fill="#0A1222" stroke="#2B4068" stroke-width="3"/><circle cx="525" cy="300" r="20" fill="#12203F" stroke="{C}" stroke-width="2"/><circle cx="525" cy="300" r="7" fill="{C}"/>'
    keys = [(500, 350), (525, 350), (550, 350), (500, 380), (525, 380), (550, 380), (500, 410), (525, 410), (550, 410)]
    for i, (kx, ky) in enumerate(keys): b += f'<circle cx="{kx}" cy="{ky}" r="9" fill="#1A2A4A" stroke="#2B4068"/>'
    b += f'<rect x="498" y="446" width="54" height="30" rx="8" fill="{G}" opacity=".9"/>' + txt(525, 467, "OPEN", 13, "#04101C", 800, "middle") + '</g>'
    for r in (50, 80, 110): b += f'<path d="M{600+r*0.2} {380-r*0.7} A{r} {r} 0 0 1 {600+r*0.2} {380+r*0.7}" fill="none" stroke="{C}" stroke-width="3" stroke-opacity="{0.9-r/160}" stroke-linecap="round"/>'
    body = txt(125, 52, "Room 412", 20, "#9DB0C7", 600)
    p = f'<rect x="28" y="70" width="194" height="150" rx="16" fill="#0B1324" stroke="{C}" stroke-opacity=".6"/>' + txt(125, 118, "Digital key", 18, "#9DB0C7", 600, "middle") + txt(125, 170, "412", 52, W, 800, "middle") + f'<rect x="48" y="240" width="154" height="44" rx="22" fill="url(#ac)"/>' + txt(125, 269, "Unlock", 17, "#04101C", 700, "middle")
    p += txt(125, 330, "Valid 14:00 – 11:00", 14, "#9DB0C7", 500, "middle") + txt(125, 356, "Access log synced", 14, G, 600, "middle")
    b += phone(760, 130, p)
    b += chip(130, 690 - 80, "Passcode created at check-in", G, 290) + chip(850, 70, "Expires at checkout", B)
    return frame("Smart lock and digital key on a phone", b)

def sync():
    def panel(x, title, rows, color):
        s = f'<g filter="url(#sh)"><rect x="{x}" y="150" width="380" height="450" rx="20" fill="url(#glass)" stroke="{color}" stroke-opacity=".5"/>' + txt(x+28, 196, title, 22, W, 700) + f'<rect x="{x+28}" y="214" width="324" height="3" rx="2" fill="{color}" opacity=".6"/>'
        for i, (a, c2, st) in enumerate(rows):
            yy = 250 + i*62
            s += f'<rect x="{x+22}" y="{yy}" width="336" height="48" rx="10" fill="#0B1324"/>' + txt(x+40, yy+30, a, 16, W, 600) + txt(x+190, yy+30, c2, 15, "#9DB0C7", 500) + f'<rect x="{x+276}" y="{yy+13}" width="68" height="22" rx="11" fill="{st[1]}" opacity=".18"/>' + txt(x+310, yy+29, st[0], 12, st[1], 700, "middle")
        return s + '</g>'
    rows1 = [("#10482 Rao", "412", ("In-house", G)), ("#10483 Khan", "305", ("Arriving", B)), ("#10484 Silva", "218", ("Checked out", "#9DB0C7")), ("#10485 Ng", "507", ("Arriving", B)), ("#10486 Haddad", "120", ("In-house", G))]
    b = panel(80, "Your PMS", rows1, B) + panel(740, "Technovyn", [(r[0], r[1], r[2]) for r in rows1], C)
    b += f'<g stroke="{C}" stroke-width="3" fill="none" stroke-linecap="round"><path d="M470 330 H730" stroke-dasharray="8 10"/><path d="M730 420 H470" stroke="{G}" stroke-dasharray="8 10"/></g><path d="M722 320 l16 10 -16 10z" fill="{C}"/><path d="M478 410 l-16 10 16 10z" fill="{G}"/>'
    b += txt(600, 300, "Reservations in", 15, C, 700, "middle") + txt(600, 462, "Status back", 15, G, 700, "middle")
    b += chip(420, 630, "Two-way sync · no double entry", G, 360)
    return frame("Two-way PMS synchronisation", b)

def concierge():
    def bub(x, y, w, t, me=False, h=44):
        fill = "url(#ac)" if me else "#13213B"; tc = "#04101C" if me else W
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}"/>' + txt(x+14, y+28, t, 14, tc, 600)
    p = txt(125, 62, "Concierge", 18, W, 700, "middle") + f'<circle cx="52" cy="58" r="6" fill="{G}"/>'
    p += bub(30, 90, 170, "Late check-out?", True) + bub(40, 150, 190, "Yes, until 13:00.", False) + bub(40, 204, 190, "Shall I note it?", False)
    p += bub(60, 268, 140, "Please", True) + bub(40, 322, 200, "Done. Front desk told.", False, 44)
    p += f'<rect x="28" y="404" width="194" height="40" rx="20" fill="#0B1324" stroke="#2B4068"/>' + txt(46, 430, "Ask anything…", 14, "#7E93AC")
    b = phone(475, 120, p, 250, 500)
    b += chip(90, 210, "Answers from your own content", C, 330) + chip(800, 260, "Routed: Housekeeping", B, 300) + chip(90, 420, "Human handover ready", G, 290) + chip(800, 470, "Multilingual replies", C, 280)
    b += f'<g stroke="{C}" stroke-opacity=".5" stroke-width="2" fill="none" stroke-dasharray="6 8"><path d="M420 233 H475"/><path d="M725 283 H800"/><path d="M380 443 H475"/><path d="M725 493 H800"/></g>'
    return frame("AI concierge chat on a guest phone", b)

def ocr():
    b = f'<g filter="url(#sh)" transform="rotate(-4 400 380)"><rect x="170" y="200" width="460" height="290" rx="22" fill="#F3F7FC"/><rect x="170" y="200" width="460" height="56" rx="22" fill="#12306A"/><rect x="170" y="234" width="460" height="22" fill="#12306A"/>' + txt(196, 238, "PASSPORT", 19, "#fff", 800) + '<rect x="196" y="282" width="120" height="150" rx="10" fill="#C7D6EA"/><circle cx="256" cy="337" r="26" fill="#8FA7C6"/><path d="M206 424 q50 -62 100 0z" fill="#8FA7C6"/>'
    for i, (k, v) in enumerate([("Surname", "RAO"), ("Given names", "ANANYA"), ("Nationality", "IND"), ("Document no.", "P1234567")]):
        b += txt(340, 296+i*36, k, 11, "#5B6E89", 600) + txt(340, 313+i*36, v, 17, "#0A1D38", 800)
    b += '<rect x="196" y="448" width="408" height="10" rx="2" fill="#C7D6EA"/><rect x="196" y="466" width="330" height="10" rx="2" fill="#C7D6EA"/></g>'
    b += f'<rect x="130" y="342" width="540" height="4" rx="2" fill="{C}"><animate attributeName="y" values="205;485;205" dur="3.4s" repeatCount="indefinite"/></rect>'
    b += f'<g stroke="{C}" stroke-width="4" fill="none" stroke-linecap="round"><path d="M140 230 v-40 h40"/><path d="M660 230 v-40 h-40"/><path d="M140 480 v40 h40"/><path d="M660 480 v40 h-40"/></g>'
    ex = f'<g filter="url(#sh)"><rect x="760" y="170" width="330" height="410" rx="20" fill="url(#glass)" stroke="{C}" stroke-opacity=".5"/>' + txt(786, 214, "Extracted", 22, W, 700)
    for i, (k, v, ok) in enumerate([("Name", "Ananya Rao", 1), ("Document", "Passport P1234567", 1), ("Nationality", "India", 1), ("Expiry", "Review", 0)]):
        col = G if ok else "#F5A623"
        ex += f'<rect x="782" y="{240+i*74}" width="286" height="58" rx="12" fill="#0B1324"/>' + txt(800, 262+i*74, k, 12, "#9DB0C7", 600) + txt(800, 284+i*74, v, 18, W, 700) + f'<circle cx="1044" cy="{269+i*74}" r="10" fill="{col}"/>'
    b += ex + '</g>' + chip(790, 620, "Human review when unsure", "#F5A623", 330)
    return frame("ID document capture with extracted fields", b)

def multi():
    b = f'<g filter="url(#sh)"><rect x="110" y="110" width="980" height="540" rx="24" fill="url(#glass)" stroke="{C}" stroke-opacity=".4"/></g>' + txt(150, 166, "Portfolio · 3 regions", 24, W, 700)
    tiles = [("Pune", "86%", G, "India"), ("Dubai", "91%", C, "UAE"), ("Riyadh", "78%", B, "Saudi Arabia")]
    for i, (n, o, col, ctry) in enumerate(tiles):
        x = 150 + i*310
        b += f'<rect x="{x}" y="200" width="280" height="200" rx="16" fill="#0B1324" stroke="{col}" stroke-opacity=".6"/>' + txt(x+24, 246, n, 26, W, 800) + txt(x+24, 272, ctry, 14, "#9DB0C7", 500) + txt(x+256, 246, o, 26, col, 800, "end") + txt(x+256, 270, "occupancy", 12, "#9DB0C7", 500, "end")
        for j in range(8):
            hgt = 20 + ((i*37 + j*53) % 60)
            b += f'<rect x="{x+24+j*30}" y="{384-hgt}" width="18" height="{hgt}" rx="4" fill="{col}" opacity="{0.45+0.07*j}"/>'
    b += f'<rect x="150" y="430" width="900" height="190" rx="16" fill="#0B1324" stroke="#1E3157"/>' + txt(176, 470, "Shared templates · roles · one view of arrivals", 17, "#9DB0C7", 600)
    for i, (a, v) in enumerate([("Arrivals today", "142"), ("Checked in digitally", "96"), ("Needs attention", "4")]):
        b += txt(190+i*290, 540, v, 50, [W, G, "#F5A623"][i], 800) + txt(190+i*290, 572, a, 15, "#9DB0C7", 500)
    return frame("Multi-property dashboard", b)

def solutions():
    b = ''
    steps = [("Before arrival", "Online pre-check-in", "Forms, ID and payment"), ("On arrival", "Kiosk or phone", "Verify, sign, done"), ("In room", "Digital key", "Access follows the stay"), ("During the stay", "AI concierge", "Answers and requests")]
    for i, (a, t, d) in enumerate(steps):
        x = 90 + i*265; y = 200 + (i % 2) * 70
        b += f'<g filter="url(#sh)"><rect x="{x}" y="{y}" width="240" height="250" rx="20" fill="url(#glass)" stroke="{[C,B,G,C][i]}" stroke-opacity=".55"/></g><circle cx="{x+40}" cy="{y+44}" r="20" fill="url(#ac)"/>' + txt(x+40, y+51, str(i+1), 20, "#04101C", 800, "middle") + txt(x+24, y+106, a, 14, "#9DB0C7", 600) + txt(x+24, y+142, t, 22, W, 800) + txt(x+24, y+174, d, 15, "#9DB0C7", 500)
        b += f'<rect x="{x+24}" y="{y+204}" width="192" height="6" rx="3" fill="#1E3157"/><rect x="{x+24}" y="{y+204}" width="{48*(i+1)}" height="6" rx="3" fill="{[C,B,G,C][i]}"/>'
        if i < 3: b += f'<path d="M{x+244} {y+125} h18" stroke="{C}" stroke-width="3" stroke-dasharray="4 5"/>'
    b += txt(600, 640, "One connected guest journey", 26, W, 800, "middle")
    return frame("Guest journey from pre-arrival to stay", b)

for fn in (kiosks, locks, sync, concierge, ocr, multi, solutions):
    (OUT / f"{fn.__name__}.svg").write_text(fn(), encoding="utf-8")
print("Visuals written to", OUT)
