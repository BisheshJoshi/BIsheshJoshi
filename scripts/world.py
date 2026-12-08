#!/usr/bin/env python3
"""Render the achievement badges and the pixel repo town (with weather).

Usage:
    GITHUB_TOKEN=... python scripts/world.py BisheshJoshi
    python scripts/world.py BisheshJoshi --demo
Writes assets/badges.svg and assets/town.svg. Standard library only.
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rpg_card  # noqa: E402

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
      commitContributionsByRepository(maxRepositories: 100) {
        repository { name }
        contributions { totalCount }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        pushedAt
        stargazerCount
        primaryLanguage { name color }
        languages(first: 5, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

FONT = "'Segoe UI', Ubuntu, sans-serif"


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def demo_data():
    user = rpg_card.demo_data()
    today = dt.date.today()
    for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            d["weekday"] = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
    names = ["aegis-cyber-range", "FitRPG", "Bitpulse", "AdGuardian-Bot", "lakhey_bud",
             "shaolink-tattoo-site", "wind_bender", "decimal_minus", "smrity", "Exypnos_Finder"]
    langs = [("Python", "#3572A5"), ("JavaScript", "#f1e05a"), ("TypeScript", "#3178c6"),
             ("Rust", "#dea584"), ("Astro", "#ff5a03")]
    rnd = random.Random(3)
    nodes = []
    for i, n in enumerate(names):
        ln = langs[i % len(langs)]
        nodes.append({"name": n, "stargazerCount": rnd.choice([0, 0, 1, 2]),
                      "pushedAt": (today - dt.timedelta(days=i * 40)).isoformat() + "T00:00:00Z",
                      "primaryLanguage": {"name": ln[0], "color": ln[1]},
                      "languages": {"edges": [{"size": 100, "node": {"name": ln[0], "color": ln[1]}}]}})
    user["repositories"] = {"totalCount": len(nodes), "nodes": nodes}
    user["contributionsCollection"]["commitContributionsByRepository"] = [
        {"repository": {"name": n}, "contributions": {"totalCount": rnd.randint(1, 120)}} for n in names[:6]]
    return user


# ---------------------------------------------------------------- badges

def badge_list(user, s):
    days = [d for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]
            for d in w["contributionDays"]]
    weekend_days = sum(1 for d in days if d["contributionCount"] and d["weekday"] in (0, 6))
    biggest_day = max((d["contributionCount"] for d in days), default=0)
    active_days = sum(1 for d in days if d["contributionCount"])
    all_langs = {e["node"]["name"] for r in user["repositories"]["nodes"] for e in r["languages"]["edges"]}
    return [
        ("🔥", "On Fire", "7-day streak", s["best"] >= 7),
        ("🌋", "Unstoppable", "30-day streak", s["best"] >= 30),
        ("💯", "Centurion", "100 contributions", s["total"] >= 100),
        ("🏔️", "Summit", "1,000 contributions", s["total"] >= 1000),
        ("📅", "Regular", "Active 100 days", active_days >= 100),
        ("⚡", "Power Day", "20+ in one day", biggest_day >= 20),
        ("🛡️", "Weekend Warrior", "10 weekend days", weekend_days >= 10),
        ("🧙", "Polyglot", "5+ languages", len(all_langs) >= 5),
        ("🏗️", "Architect", "10+ public repos", s["repos"] >= 10),
        ("⭐", "First Star", "Earn a star", s["stars"] >= 1),
        ("🌟", "Star Collector", "Earn 25 stars", s["stars"] >= 25),
        ("👑", "Max Level", "Reach level 30", s["level"] >= 30),
    ]


def render_badges(badges):
    cols, tw, th, gap = 6, 128, 104, 8
    W = cols * tw + (cols - 1) * gap + 32
    rows = math.ceil(len(badges) / cols)
    H = 56 + rows * th + (rows - 1) * gap + 16
    got = sum(1 for b in badges if b[3])
    tiles = []
    for i, (icon, name, desc, ok) in enumerate(badges):
        x = 16 + (i % cols) * (tw + gap)
        y = 56 + (i // cols) * (th + gap)
        if ok:
            tiles.append(
                f'<g><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="12" fill="#f4b942" fill-opacity=".1" stroke="#f4b942" stroke-opacity=".6"/>'
                f'<circle cx="{x + tw / 2}" cy="{y + 34}" r="22" fill="#f4b942" fill-opacity=".18"/>'
                f'<text x="{x + tw / 2}" y="{y + 43}" text-anchor="middle" font-size="24">{icon}</text>'
                f'<g clip-path="url(#t{i})"><rect class="shine" style="animation-delay:{i * 0.35:.2f}s" x="{x - 30}" y="{y}" width="24" height="{th}" fill="#fff" fill-opacity=".12"/></g>'
                f'<clipPath id="t{i}"><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="12"/></clipPath>'
                f'<text x="{x + tw / 2}" y="{y + 76}" text-anchor="middle" class="n">{escape(name)}</text>'
                f'<text x="{x + tw / 2}" y="{y + 93}" text-anchor="middle" class="d">{escape(desc)}</text></g>')
        else:
            tiles.append(
                f'<g opacity=".45"><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="12" fill="#ffffff" fill-opacity=".03" stroke="#a9b1d6" stroke-opacity=".3" stroke-dasharray="4 4"/>'
                f'<text x="{x + tw / 2}" y="{y + 43}" text-anchor="middle" font-size="24" filter="url(#grey)">{icon}</text>'
                f'<text x="{x + tw / 2}" y="{y + 76}" text-anchor="middle" class="n" fill-opacity=".7">🔒 {escape(name)}</text>'
                f'<text x="{x + tw / 2}" y="{y + 93}" text-anchor="middle" class="d">{escape(desc)}</text></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .h {{ font: 700 16px {FONT}; fill: #f8f9fa; }}
  .c {{ font: 600 13px {FONT}; fill: #f4b942; }}
  .n {{ font: 700 12px {FONT}; fill: #f8f9fa; }}
  .d {{ font: 500 10.5px {FONT}; fill: #a9b1d6; }}
  .shine {{ animation: shine 4s ease-in-out infinite; }}
  @keyframes shine {{ 0% {{ transform: translateX(0); }} 30%,100% {{ transform: translateX(200px); }} }}
</style>
<defs><filter id="grey"><feColorMatrix type="saturate" values="0"/></filter>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1a1b2e"/><stop offset="1" stop-color="#2b1530"/></linearGradient></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bg)" stroke="#f4b942" stroke-opacity=".5" stroke-width="2"/>
<text x="16" y="36" class="h">🏆 Achievements</text>
<text x="{W - 16}" y="36" text-anchor="end" class="c">{got} / {len(badges)} unlocked</text>
{"".join(tiles)}
</svg>
'''


# ---------------------------------------------------------------- town + weather

def weather_for(week, today):
    total, peak = sum(week), max(week) if week else 0
    winter = today.month in (12, 1, 2)
    if peak >= 15 or total >= 40:
        return "storm", "⛈️ Stormy", "a coding storm this week"
    if total >= 10:
        return "sun", "☀️ Sunny", "a productive week"
    if total >= 3:
        return "cloud", "⛅ Cloudy", "a chill week"
    if winter:
        return "snow", "❄️ Snowing", "a quiet, snowy week"
    return "rain", "🌧️ Rainy", "a quiet week"


def sky_layer(kind, W, H, rnd):
    out = []
    if kind == "sun":
        out.append(f'<g class="spin" style="transform-origin:{W - 90}px 60px">' + "".join(
            f'<rect x="{W - 92}" y="14" width="4" height="16" rx="2" fill="#f4b942" transform="rotate({a} {W - 90} 60)"/>'
            for a in range(0, 360, 30)) + "</g>")
        out.append(f'<circle cx="{W - 90}" cy="60" r="24" fill="#f4b942"/>')
    if kind in ("cloud", "storm", "rain", "snow"):
        shade = "#5c6378" if kind in ("storm", "rain") else "#c0caf5"
        if kind == "cloud":
            out.append(f'<circle cx="{W - 90}" cy="56" r="22" fill="#f4b942"/>')
        for i, (cx, cy, sc) in enumerate([(120, 50, 1), (380, 38, 1.3), (640, 58, 1.1), (820, 40, .9)]):
            out.append(
                f'<g class="drift" style="animation-delay:-{i * 3}s" opacity=".9"><g transform="translate({cx} {cy}) scale({sc})">'
                f'<ellipse cx="0" cy="0" rx="40" ry="16" fill="{shade}"/><ellipse cx="-18" cy="-8" rx="20" ry="14" fill="{shade}"/>'
                f'<ellipse cx="14" cy="-12" rx="22" ry="16" fill="{shade}"/></g></g>')
    if kind in ("rain", "storm"):
        drops = "".join(
            f'<rect class="rain" style="animation-delay:-{rnd.random():.2f}s;animation-duration:{.6 + rnd.random() * .4:.2f}s" '
            f'x="{rnd.randint(0, W)}" y="{rnd.randint(40, 200)}" width="1.5" height="10" fill="#4cc9f0" opacity=".6"/>'
            for _ in range(70))
        out.append(drops)
    if kind == "snow":
        out.append("".join(
            f'<circle class="snow" style="animation-delay:-{rnd.random() * 6:.2f}s;animation-duration:{5 + rnd.random() * 4:.2f}s" '
            f'cx="{rnd.randint(0, W)}" cy="{rnd.randint(-20, 120)}" r="{rnd.choice([1.5, 2, 2.5])}" fill="#fff" opacity=".85"/>'
            for _ in range(60)))
    if kind == "storm":
        out.append(f'<polygon class="bolt" points="{W * .55},60 {W * .53},110 {W * .56},110 {W * .52},170 {W * .6},95 {W * .565},95 {W * .59},60" fill="#f4b942"/>')
        out.append(f'<rect class="flash" width="{W}" height="{H}" fill="#fff"/>')
    return "".join(out)


def render_town(user, login, today):
    W, H, GROUND = 840, 340, 282
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = sorted((d for w in cal["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"])
    week = [d["contributionCount"] for d in days[-7:]]
    kind, label, blurb = weather_for(week, today)

    commits = {c["repository"]["name"]: c["contributions"]["totalCount"]
               for c in user["contributionsCollection"]["commitContributionsByRepository"]}
    repos = [r for r in user["repositories"]["nodes"] if r["name"].lower() != login.lower()][:10]
    n = max(1, len(repos))
    slot = (W - 60) / n
    bw = min(62, slot - 14)
    rnd = random.Random(int(hashlib.sha256(f"{login}{today}".encode()).hexdigest(), 16))

    sky = {"sun": ("#4cc9f0", "#a8e0ff"), "cloud": ("#5a7fa8", "#9fb7d1"), "rain": ("#2c3e55", "#4a5d75"),
           "snow": ("#3b4a6b", "#7d8fb3"), "storm": ("#151826", "#2c2f45")}[kind]

    buildings = []
    for i, r in enumerate(repos):
        c = commits.get(r["name"], 0)
        h = int(46 + min(124, math.sqrt(c) * 22))
        x = 30 + i * slot + (slot - bw) / 2
        y = GROUND - h
        color = (r.get("primaryLanguage") or {}).get("color") or "#7a7f99"
        pushed = dt.date.fromisoformat(r["pushedAt"][:10])
        stale = (today - pushed).days > 120
        body = [f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{h}" fill="{color}" {"filter=\"url(#dust)\"" if stale else ""}/>',
                f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{h}" fill="#000" fill-opacity=".25"/>',
                f'<rect x="{x - 3:.1f}" y="{y - 6}" width="{bw + 6:.1f}" height="6" fill="#1d1d2c"/>']
        # windows
        cols = max(2, int(bw // 14))
        for wy in range(y + 10, GROUND - 16, 16):
            for wc in range(cols):
                wx = x + 6 + wc * ((bw - 12) / cols)
                lit = not stale and rnd.random() < 0.55
                cls = f' class="win" style="animation-delay:{rnd.random() * 5:.2f}s"' if lit and rnd.random() < .3 else ""
                body.append(f'<rect{cls} x="{wx:.1f}" y="{wy}" width="6" height="8" fill="{"#ffd166" if lit else "#1d1d2c"}" opacity="{".95" if lit else ".55"}"/>')
        # door
        body.append(f'<rect x="{x + bw / 2 - 5:.1f}" y="{GROUND - 14}" width="10" height="14" fill="#1d1d2c"/>')
        if r["stargazerCount"]:
            body.append(f'<text x="{x + bw / 2:.1f}" y="{y - 12}" text-anchor="middle" font-size="12">⭐</text>')
        if stale:
            cx0, cy0 = x + bw, y
            body.append(f'<g stroke="#e6e6e6" stroke-opacity=".7" stroke-width=".8" fill="none">'
                        f'<path d="M{cx0:.1f} {cy0} l-20 0 M{cx0:.1f} {cy0} l0 20 M{cx0:.1f} {cy0} l-15 15"/>'
                        f'<path d="M{cx0 - 7:.1f} {cy0} q2 4 {7:.1f} {7} M{cx0 - 14:.1f} {cy0} q4 8 {14:.1f} {14}"/></g>'
                        f'<g class="spider"><line x1="{cx0 - 10:.1f}" y1="{cy0}" x2="{cx0 - 10:.1f}" y2="{cy0 + 26}" stroke="#ccc" stroke-width=".6"/>'
                        f'<circle cx="{cx0 - 10:.1f}" cy="{cy0 + 28}" r="2.5" fill="#1d1d2c"/></g>')
        buildings.append("".join(body))

    week_total = sum(week)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .t {{ font: 700 16px {FONT}; fill: #fff; }}
  .s {{ font: 500 12px {FONT}; fill: #f0f0f0; }}
  .lbl {{ font: 600 10px {FONT}; fill: #c0caf5; }}
  .spin {{ animation: spin 20s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
  .drift {{ animation: drift 14s ease-in-out infinite alternate; }}
  @keyframes drift {{ from {{ transform: translateX(-30px); }} to {{ transform: translateX(30px); }} }}
  .rain {{ animation: rain .8s linear infinite; }}
  @keyframes rain {{ from {{ transform: translate(0, -60px); }} to {{ transform: translate(-10px, 120px); }} }}
  .snow {{ animation: snow 6s linear infinite; }}
  @keyframes snow {{ from {{ transform: translate(0, -40px); }} 50% {{ transform: translate(8px, 90px); }} to {{ transform: translate(-4px, 260px); }} }}
  .bolt {{ animation: bolt 5s steps(1) infinite; opacity: 0; }}
  @keyframes bolt {{ 0%, 88% {{ opacity: 0; }} 90%, 93% {{ opacity: 1; }} 95% {{ opacity: 0; }} 96% {{ opacity: 1; }} 98% {{ opacity: 0; }} }}
  .flash {{ animation: flash 5s steps(1) infinite; opacity: 0; }}
  @keyframes flash {{ 0%, 89% {{ opacity: 0; }} 90% {{ opacity: .25; }} 92% {{ opacity: 0; }} 96% {{ opacity: .15; }} 97% {{ opacity: 0; }} }}
  .win {{ animation: win 6s ease-in-out infinite; }}
  @keyframes win {{ 0%, 70%, 100% {{ opacity: .95; }} 80% {{ opacity: .1; }} }}
  .spider {{ animation: spider 3s ease-in-out infinite; }}
  @keyframes spider {{ 0%,100% {{ transform: translateY(0); }} 50% {{ transform: translateY(8px); }} }}
</style>
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient>
  <filter id="dust"><feColorMatrix type="saturate" values="0.15"/></filter>
  <clipPath id="frame"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
{sky_layer(kind, W, H, rnd)}
<path d="M0 {GROUND - 40} L90 {GROUND - 90} L170 {GROUND - 50} L260 {GROUND - 110} L360 {GROUND - 55} L470 {GROUND - 100} L580 {GROUND - 45} L690 {GROUND - 95} L840 {GROUND - 50} V {GROUND} H 0 Z" fill="#000" fill-opacity=".15"/>
{"".join(buildings)}
<rect y="{GROUND}" width="{W}" height="{H - GROUND}" fill="#1a1b2e"/>
<rect y="{GROUND}" width="{W}" height="3" fill="{"#f0f4ff" if kind == "snow" else "#3a7d44"}"/>
{"".join(f'<text x="{30 + i * slot + slot / 2:.1f}" y="{GROUND + 20}" text-anchor="middle" class="lbl">{escape(r["name"] if len(r["name"]) <= 11 else r["name"][:10] + "…")}</text>' for i, r in enumerate(repos))}
<rect x="14" y="14" width="290" height="50" rx="10" fill="#000" fill-opacity=".35"/>
<text x="26" y="36" class="t">{label} in Repo Town</text>
<text x="26" y="54" class="s">{week_total} contributions in 7 days: {escape(blurb)}</text>
<text x="{W - 14}" y="{H - 12}" text-anchor="end" class="lbl" fill-opacity=".7">taller = more commits this year · cobwebs = untouched 4+ months</text>
</g>
</svg>
'''


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    login = args[0] if args else "BisheshJoshi"
    outdir = args[1] if len(args) > 1 else "assets"
    if "--demo" in sys.argv:
        user = demo_data()
    else:
        token = os.environ.get("GITHUB_TOKEN") or sys.exit("Set GITHUB_TOKEN, or pass --demo")
        user = fetch(login, token)
    today = dt.date.today()
    s = rpg_card.stats(user)
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "badges.svg"), "w", encoding="utf-8") as f:
        f.write(render_badges(badge_list(user, s)))
    with open(os.path.join(outdir, "town.svg"), "w", encoding="utf-8") as f:
        f.write(render_town(user, login, today))
    print("wrote badges.svg and town.svg")


if __name__ == "__main__":
    main()
