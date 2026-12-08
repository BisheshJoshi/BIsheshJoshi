#!/usr/bin/env python3
"""Community boss fight. Visitors attack by opening an issue titled "boss: attack".

Usage:
    python scripts/boss.py attack <login> <issue-number>   # apply a hit, write reply to boss/reply.md
    python scripts/boss.py render                           # just redraw assets/boss.svg
State lives in boss/state.json. Standard library only.
"""
import datetime as dt
import json
import os
import random
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "boss", "state.json")
REPLY = os.path.join(ROOT, "boss", "reply.md")
SVG = os.path.join(ROOT, "assets", "boss.svg")
FONT = "'Segoe UI', Ubuntu, sans-serif"
COOLDOWN_MIN = 10

BOSSES = [
    ("The Merge Conflict", "#e63946"),
    ("Null Pointer Hydra", "#9b5de5"),
    ("Flaky Test Phantom", "#4cc9f0"),
    ("Legacy Code Golem", "#8d99ae"),
    ("Infinite Loop Wyrm", "#06d6a0"),
    ("Dependency Hell Demon", "#f77f00"),
    ("The Production Outage", "#ff006e"),
]

# 14x12 boss sprite; B = body (boss colour), D = dark, W = white, Y = gold
SPRITE = [
    "..Y........Y..",
    "..YY......YY..",
    "...BBBBBBBB...",
    "..BBBBBBBBBB..",
    ".BBWWBBBBWWBB.",
    ".BBWDBBBBDWBB.",
    "BBBBBBBBBBBBBB",
    "BBBDWDWDWDWBBB",
    "BBBDDDDDDDDBBB",
    ".BBBBBBBBBBBB.",
    ".BB..BBBB..BB.",
    ".DD..DDDD..DD.",
]
ATTACKS = ["slashed", "fireballed", "rubber-ducked", "git-reset", "force-pushed", "refactored",
           "linted", "unit-tested", "kicked", "semicolon-yeeted"]


def new_boss(gen):
    name, color = BOSSES[gen % len(BOSSES)]
    hp = 100 + gen * 50
    return {"gen": gen, "name": name, "color": color, "hp": hp, "max_hp": hp}


def load():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"boss": new_boss(0), "log": [], "slayers": [], "defeated": 0, "hits": {}}


def save(state):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def attack(state, login, issue):
    now = dt.datetime.now(dt.timezone.utc)
    last = next((h for h in reversed(state["log"]) if h["who"] == login), None)
    if last and (now - dt.datetime.fromisoformat(last["at"])).total_seconds() < COOLDOWN_MIN * 60:
        return f"😮‍💨 @{login}, you're out of stamina! Rest for {COOLDOWN_MIN} minutes and try again."

    rnd = random.Random(f"{login}-{issue}-{now.isoformat()}")
    boss = state["boss"]
    crit = rnd.random() < 0.15
    dmg = rnd.randint(6, 14) * (3 if crit else 1)
    move = rnd.choice(ATTACKS)
    boss["hp"] = max(0, boss["hp"] - dmg)
    state["hits"][login] = state["hits"].get(login, 0) + 1
    state["log"].append({"who": login, "dmg": dmg, "crit": crit, "move": move, "at": now.isoformat()})
    state["log"] = state["log"][-50:]

    msg = [f"⚔️ @{login} {move} **{boss['name']}** for **{dmg}** damage" + (" 💥 **CRITICAL HIT!**" if crit else "") + "."]
    if boss["hp"] == 0:
        state["defeated"] += 1
        state["slayers"].append({"who": login, "boss": boss["name"], "at": now.date().isoformat()})
        msg.append(f"\n🏆 **{boss['name']} has been defeated!** You landed the final blow and joined the Hall of Slayers.")
        state["boss"] = new_boss(boss["gen"] + 1)
        msg.append(f"\n👹 But wait... **{state['boss']['name']}** appears with {state['boss']['max_hp']} HP!")
    else:
        msg.append(f"\n❤️ {boss['hp']} / {boss['max_hp']} HP left. Bring friends!")
    msg.append("\nYour attack is now on the profile: https://github.com/BisheshJoshi")
    return "\n".join(msg)


def sprite_svg(x, y, px, color):
    pal = {"B": color, "D": "#1d1d2c", "W": "#f8f9fa", "Y": "#f4b942"}
    return "".join(
        f'<rect x="{x + c * px}" y="{y + r * px}" width="{px}" height="{px}" fill="{pal[ch]}"/>'
        for r, row in enumerate(SPRITE) for c, ch in enumerate(row) if ch in pal)


def render(state):
    W, H = 840, 250
    b = state["boss"]
    frac = b["hp"] / b["max_hp"]
    bar_w = 330
    hp_color = "#06d6a0" if frac > .5 else "#f4b942" if frac > .2 else "#e63946"
    log_rows = []
    for i, h in enumerate(reversed(state["log"][-5:])):
        txt = f'@{h["who"]} {h["move"]} for {h["dmg"]}' + (" 💥" if h["crit"] else "")
        log_rows.append(f'<text x="560" y="{92 + i * 20}" class="log" opacity="{1 - i * .15:.2f}">{escape(txt)}</text>')
    if not log_rows:
        log_rows.append('<text x="560" y="92" class="log">No hits yet. Be the first! ⚔️</text>')
    top = sorted(state["hits"].items(), key=lambda kv: -kv[1])[:3]
    slayer = state["slayers"][-1]["who"] if state["slayers"] else "nobody yet"
    medals = ["🥇", "🥈", "🥉"]
    top_txt = "   ".join(f"{medals[i]} @{w} ({n})" for i, (w, n) in enumerate(top)) or "—"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
  .t {{ font: 800 22px {FONT}; fill: #f8f9fa; }}
  .lbl {{ font: 600 12px {FONT}; fill: #a9b1d6; letter-spacing: 1px; }}
  .v {{ font: 700 14px {FONT}; fill: #f8f9fa; }}
  .log {{ font: 500 12.5px {FONT}; fill: #c0caf5; }}
  .boss {{ animation: idle 1.2s ease-in-out infinite; }}
  @keyframes idle {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(-5px) }} }}
  .hurt {{ animation: hurt 3s steps(1) infinite; }}
  @keyframes hurt {{ 0%, 90% {{ opacity: 0 }} 92%, 96% {{ opacity: .6 }} 94%, 98% {{ opacity: 0 }} }}
  .hp {{ animation: drain 1.5s ease-out both; transform-box: fill-box; transform-origin: left; }}
  @keyframes drain {{ from {{ transform: scaleX(1.15) }} to {{ transform: scaleX(1) }} }}
  .glow {{ animation: glow 2s ease-in-out infinite; }}
  @keyframes glow {{ 0%,100% {{ opacity: .25 }} 50% {{ opacity: .55 }} }}
</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1a1b2e"/><stop offset="1" stop-color="#2b1530"/></linearGradient></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#bg)" stroke="{b["color"]}" stroke-opacity=".7" stroke-width="2"/>
<ellipse class="glow" cx="110" cy="200" rx="70" ry="10" fill="{b["color"]}"/>
<g class="boss">{sprite_svg(40, 40, 10, b["color"])}<g class="hurt">{sprite_svg(40, 40, 10, "#ffffff")}</g></g>

<text x="210" y="50" class="lbl">BOSS #{b["gen"] + 1}</text>
<text x="210" y="78" class="t">{escape(b["name"])}</text>
<rect x="210" y="94" width="{bar_w}" height="16" rx="8" fill="#ffffff" fill-opacity=".1"/>
<rect class="hp" x="210" y="94" width="{max(4, int(bar_w * frac))}" height="16" rx="8" fill="{hp_color}"/>
<text x="210" y="130" class="v">❤️ {b["hp"]} / {b["max_hp"]} HP</text>
<text x="210" y="168" class="lbl">BOSSES DEFEATED</text><text x="210" y="190" class="v">☠️ {state["defeated"]}</text>
<text x="370" y="168" class="lbl">LAST SLAYER</text><text x="370" y="190" class="v">🏆 {escape(slayer if slayer == "nobody yet" else "@" + slayer)}</text>
<text x="210" y="226" class="lbl">TOP FIGHTERS</text><text x="320" y="226" class="log">{escape(top_txt)}</text>

<rect x="548" y="40" width="276" height="150" rx="10" fill="#000" fill-opacity=".25"/>
<text x="560" y="64" class="lbl">⚔️ BATTLE LOG</text>
{"".join(log_rows)}
</svg>
'''


def bump_readme(version):
    """Give the boss image a new URL after each hit so GitHub's image cache can't serve a stale one."""
    import re
    path = os.path.join(ROOT, "README.md")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    new = re.sub(r'assets/boss\.svg(\?v=\d+)?"', f'assets/boss.svg?v={version}"', text)
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def main():
    state = load()
    if len(sys.argv) >= 4 and sys.argv[1] == "attack":
        reply = attack(state, sys.argv[2], sys.argv[3])
        save(state)
        with open(REPLY, "w", encoding="utf-8") as f:
            f.write(reply + "\n")
        print(reply)
    elif not os.path.exists(STATE):
        save(state)
    bump_readme(len(state["log"]) + 100 * state["defeated"])
    os.makedirs(os.path.dirname(SVG), exist_ok=True)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(render(state))


if __name__ == "__main__":
    main()
