#!/usr/bin/env python3
"""Render an animated RPG character card from a GitHub user's contribution data.

Usage:
    GITHUB_TOKEN=... python scripts/rpg_card.py BisheshJoshi assets/rpg-card.svg
    python scripts/rpg_card.py BisheshJoshi assets/rpg-card.svg --demo   # fake data, no token

No third-party packages needed.
"""
import datetime as dt
import hashlib
import json
import math
import os
import random
import sys
import urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

CLASSES = {
    "Python": "Code Mage",
    "JavaScript": "Web Rogue",
    "TypeScript": "Type Paladin",
    "Rust": "Iron Smith",
    "C#": "Game Warlock",
    "HTML": "Pixel Bard",
    "CSS": "Style Druid",
    "Astro": "Star Ranger",
    "Java": "Bean Knight",
    "Go": "Gopher Monk",
}

QUESTS = [
    "Slay one bug before lunch",
    "Write a commit message you're proud of",
    "Refactor a function nobody understands",
    "Ship something tiny",
    "Close a stale TODO",
    "Pet the rubber duck",
    "Add one test that actually fails first",
    "Push to a side project",
    "Delete more code than you write",
    "Read someone else's code",
    "Name a variable properly",
    "Touch grass, then touch keyboard",
]

TITLES = [(0, "Novice"), (5, "Apprentice"), (10, "Adventurer"), (20, "Veteran"),
          (30, "Champion"), (45, "Legend"), (60, "Mythic")]


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def demo_data():
    rnd = random.Random(7)
    today = dt.date.today()
    days = []
    for i in range(364, -1, -1):
        d = today - dt.timedelta(days=i)
        days.append({"date": d.isoformat(), "contributionCount": rnd.choice([0, 0, 1, 2, 3, 5, 8])})
    days[-1]["contributionCount"] = 4
    weeks = [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]
    langs = [("Python", "#3572A5", 50), ("JavaScript", "#f1e05a", 30), ("TypeScript", "#3178c6", 15)]
    return {
        "contributionsCollection": {"contributionCalendar": {
            "totalContributions": sum(d["contributionCount"] for d in days), "weeks": weeks}},
        "repositories": {"totalCount": 14, "nodes": [{
            "stargazerCount": 3,
            "languages": {"edges": [{"size": s, "node": {"name": n, "color": c}} for n, c, s in langs]},
        }]},
    }


def stats(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    counts = [d["contributionCount"] for d in days]

    # Current streak: today may still be empty, so start from yesterday in that case.
    i = len(counts) - 1
    if counts and counts[i] == 0:
        i -= 1
    streak = 0
    while i >= 0 and counts[i] > 0:
        streak += 1
        i -= 1

    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)

    lang_size, lang_color = {}, {}
    stars = 0
    for repo in user["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            lang_size[n] = lang_size.get(n, 0) + e["size"]
            lang_color[n] = e["node"]["color"] or "#888888"
    total_size = sum(lang_size.values()) or 1
    langs = sorted(lang_size.items(), key=lambda kv: -kv[1])[:4]
    langs = [(n, lang_color[n], s / total_size) for n, s in langs]

    xp = cal["totalContributions"] * 10 + stars * 25
    level = int(math.sqrt(xp / 40)) + 1
    xp_this = 40 * (level - 1) ** 2
    xp_next = 40 * level ** 2
    progress = (xp - xp_this) / max(1, xp_next - xp_this)

    title = [t for lv, t in TITLES if level >= lv][-1]
    klass = CLASSES.get(langs[0][0], "Wandering Coder") if langs else "Wandering Coder"

    return {
        "total": cal["totalContributions"], "streak": streak, "best": best,
        "repos": user["repositories"]["totalCount"], "stars": stars,
        "xp": xp, "level": level, "progress": progress, "title": title, "klass": klass,
        "langs": langs, "week": counts[-7:],
    }


# 12x12 pixel mask sprite (a Lakhey-inspired grinning demon mask). One char per pixel.
SPRITE = [
    "..G......G..",
    ".GG.RRRR.GG.",
    ".GRRRRRRRRG.",
    "RRRRRRRRRRRR",
    "RRWWRRRRWWRR",
    "RRWKRRRRKWRR",
    "RRRRRGGRRRRR",
    "RRRRRRRRRRRR",
    "RWKWKWKWKWRR",
    ".RWWWWWWWWR.",
    "..RRRRRRRR..",
    "...GG..GG...",
]
PALETTE = {"R": "#e63946", "G": "#f4b942", "W": "#f8f9fa", "K": "#1d1d2c"}


def sprite_svg(x, y, px):
    rects = []
    for r, row in enumerate(SPRITE):
        for c, ch in enumerate(row):
            if ch in PALETTE:
                rects.append(f'<rect x="{x + c * px}" y="{y + r * px}" width="{px}" height="{px}" fill="{PALETTE[ch]}"/>')
    return "".join(rects)


def render(login, s, today):
    W, H = 840, 260
    seed = int(hashlib.sha256(f"{login}{today}".encode()).hexdigest(), 16)
    quest = QUESTS[seed % len(QUESTS)]
    bar_w = 240
    xp_w = max(6, int(bar_w * s["progress"]))
    hp_w = max(6, int(bar_w * min(1, s["streak"] / 30)))

    week_max = max(s["week"]) or 1
    week_bars = []
    for i, c in enumerate(s["week"]):
        h = 6 + int(44 * c / week_max)
        week_bars.append(
            f'<rect class="wk" style="animation-delay:{0.1 * i:.1f}s" x="{650 + i * 22}" y="{200 - h}" '
            f'width="14" height="{h}" rx="2" fill="{"#f4b942" if i == 6 else "#4cc9f0"}"/>')

    lang_rows, lx = [], 470
    for n, color, frac in s["langs"]:
        lang_rows.append(
            f'<circle cx="{lx}" cy="226" r="5" fill="{escape(color)}"/>'
            f'<text x="{lx + 10}" y="230" class="small">{escape(n)} {frac * 100:.0f}%</text>')
        lx += 95 if len(n) < 8 else 120
    lang_rows = lang_rows[:3]

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .t {{ font: 700 22px 'Segoe UI', Ubuntu, sans-serif; fill: #f8f9fa; }}
  .sub {{ font: 600 14px 'Segoe UI', Ubuntu, sans-serif; fill: #f4b942; }}
  .lbl {{ font: 600 12px 'Segoe UI', Ubuntu, sans-serif; fill: #a9b1d6; letter-spacing: 1px; }}
  .val {{ font: 700 18px 'Segoe UI', Ubuntu, sans-serif; fill: #f8f9fa; }}
  .small {{ font: 500 12px 'Segoe UI', Ubuntu, sans-serif; fill: #c0caf5; }}
  .quest {{ font: italic 600 13px 'Segoe UI', Ubuntu, sans-serif; fill: #f8f9fa; }}
  .bob {{ animation: bob 1.6s ease-in-out infinite; }}
  @keyframes bob {{ 0%,100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-6px); }} }}
  .fill {{ animation: grow 1.4s ease-out both; transform-box: fill-box; transform-origin: left; }}
  @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  .wk {{ animation: rise .8s ease-out both; transform-box: fill-box; transform-origin: bottom; }}
  @keyframes rise {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
  .spark {{ animation: twinkle 2s ease-in-out infinite; }}
  @keyframes twinkle {{ 0%,100% {{ opacity: .15; }} 50% {{ opacity: 1; }} }}
  .shadow {{ animation: shadow 1.6s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes shadow {{ 0%,100% {{ transform: scaleX(1); opacity:.5 }} 50% {{ transform: scaleX(.75); opacity:.25 }} }}
</style>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#1a1b2e"/><stop offset="1" stop-color="#2b1530"/>
  </linearGradient>
  <linearGradient id="xp" x1="0" x2="1"><stop offset="0" stop-color="#f4b942"/><stop offset="1" stop-color="#f77f00"/></linearGradient>
  <linearGradient id="hp" x1="0" x2="1"><stop offset="0" stop-color="#e63946"/><stop offset="1" stop-color="#ff6b81"/></linearGradient>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bg)" stroke="#f4b942" stroke-opacity=".5" stroke-width="2"/>
<circle class="spark" cx="40" cy="40" r="2" fill="#f4b942"/>
<circle class="spark" style="animation-delay:.7s" cx="200" cy="30" r="1.5" fill="#4cc9f0"/>
<circle class="spark" style="animation-delay:1.3s" cx="180" cy="225" r="2" fill="#f4b942"/>

<ellipse class="shadow" cx="110" cy="214" rx="48" ry="7" fill="#000"/>
<g class="bob">{sprite_svg(50, 70, 10)}</g>
<text x="110" y="52" text-anchor="middle" class="lbl">LV {s["level"]}</text>

<text x="230" y="50" class="t">{escape(login)}</text>
<text x="230" y="72" class="sub">{escape(s["title"])} {escape(s["klass"])}</text>

<text x="230" y="104" class="lbl">XP  {s["xp"]:,}</text>
<rect x="320" y="93" width="{bar_w}" height="12" rx="6" fill="#ffffff" fill-opacity=".1"/>
<rect class="fill" x="320" y="93" width="{xp_w}" height="12" rx="6" fill="url(#xp)"/>

<text x="230" y="128" class="lbl">STREAK</text>
<rect x="320" y="117" width="{bar_w}" height="12" rx="6" fill="#ffffff" fill-opacity=".1"/>
<rect class="fill" style="animation-delay:.2s" x="320" y="117" width="{hp_w}" height="12" rx="6" fill="url(#hp)"/>
<text x="{320 + bar_w + 8}" y="128" class="small">{s["streak"]}d (best {s["best"]})</text>

<text x="230" y="165" class="lbl">COMMITS / YR</text><text x="230" y="188" class="val">{s["total"]:,}</text>
<text x="350" y="165" class="lbl">REPOS</text><text x="350" y="188" class="val">{s["repos"]}</text>
<text x="430" y="165" class="lbl">STARS</text><text x="430" y="188" class="val">{s["stars"]}</text>

<text x="230" y="230" class="lbl">SKILLS</text>
<g transform="translate(-170 0)">{"".join(lang_rows)}</g>

<text x="650" y="140" class="lbl">LAST 7 DAYS</text>
{"".join(week_bars)}

<rect x="520" y="22" width="300" height="56" rx="10" fill="#000" fill-opacity=".25"/>
<text x="534" y="44" class="lbl">⚔ TODAY'S QUEST</text>
<text x="534" y="66" class="quest">{escape(quest)}</text>
</svg>
'''


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    login = args[0] if args else "BisheshJoshi"
    out = args[1] if len(args) > 1 else "assets/rpg-card.svg"
    if "--demo" in sys.argv:
        user = demo_data()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Set GITHUB_TOKEN, or pass --demo")
        user = fetch(login, token)
    svg = render(login, stats(user), dt.date.today().isoformat())
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
