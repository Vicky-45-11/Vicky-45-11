# draws assets/stats.svg from my GitHub data, run daily by .github/workflows/stats.yml
import json, os, urllib.request
from datetime import date

query = """{ user(login: "Vicky-45-11") {
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { date weekday contributionCount contributionLevel } } } }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    nodes { languages(first: 15) { edges { size node { name color } } } } }
} }"""

req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": query}).encode(),
    headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
user = json.load(urllib.request.urlopen(req))["data"]["user"]
cal = user["contributionsCollection"]["contributionCalendar"]
weeks = cal["weeks"]
days = [d for w in weeks for d in w["contributionDays"]]

# streaks
best = run = active = 0
for d in days:
    if d["contributionCount"] > 0:
        run += 1
        active += 1
        best = max(best, run)
    else:
        run = 0
current = 0
for i in range(len(days) - 1, -1, -1):
    if days[i]["contributionCount"] > 0:
        current += 1
    elif i < len(days) - 1:   # today can still be empty
        break

# languages
sizes, colors = {}, {}
for repo in user["repositories"]["nodes"]:
    for e in repo["languages"]["edges"]:
        name = e["node"]["name"]
        sizes[name] = sizes.get(name, 0) + e["size"]
        colors[name] = e["node"]["color"] or "#8b949e"
total = sum(sizes.values()) or 1
top = sorted(sizes, key=sizes.get, reverse=True)[:4]
langs = [(n, sizes[n] * 100 / total, colors[n]) for n in top]
rest = 100 - sum(p for _, p, _ in langs)
if rest > 0.5:
    langs.append(("Other", rest, "#f1e05a"))

s = ["""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="540" viewBox="0 0 900 540">
<style>text{font-family:Consolas,Menlo,monospace}
.b{stroke-dasharray:180 2650;animation:run 8s linear infinite}
.f{animation:flame 1s ease-in-out infinite}
.g{animation:glow 2.4s ease-in-out infinite}
@keyframes run{to{stroke-dashoffset:-2830}}
@keyframes flame{50%{transform:translateY(-4px)}}
@keyframes glow{50%{opacity:.45}}</style>
<rect x="3" y="3" width="894" height="534" rx="16" fill="#0d1117" stroke="#a978ff" stroke-opacity=".3" stroke-width="2"/>
<rect class="b" x="3" y="3" width="894" height="534" rx="16" fill="none" stroke="#a978ff" stroke-width="3"/>
<text x="32" y="42" font-size="14" letter-spacing="3" fill="#a978ff">PLAYER STATS</text>
<text x="868" y="42" font-size="12" text-anchor="end" fill="#8b949e">last 12 months</text>"""]

def text(x, y, value, size=12, color="#8b949e", extra=""):
    s.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{value}</text>')

tiles = [(cal["totalContributions"], "XP EARNED", "contributions", "#4f9bff"),
         (current, "COMBO", "day streak", "#ffb14f"),
         (best, "BEST COMBO", "longest streak", "#ff5c7a"),
         (active, "DAYS PLAYED", "active days", "#34d399")]
for i, (num, title, label, color) in enumerate(tiles):
    x = 32 + i * 212
    s.append(f'<rect x="{x}" y="62" width="200" height="110" rx="10" fill="#161b22" stroke="{color}" stroke-opacity=".6"/>')
    text(x + 16, 88, title, 12, color, 'letter-spacing="2"')
    text(x + 16, 134, num, 40, "#ffffff", 'font-weight="bold"')
    text(x + 16, 158, label)

flame = ["...#..", "..##..", "..###.", ".####.", "##oo##", "#oooo#", ".#oo#."]
for y, row in enumerate(flame):
    for x, ch in enumerate(row):
        if ch != ".":
            color = "#ffb14f" if ch == "#" else "#ffe08a"
            s.append(f'<rect class="f" x="{388 + x * 6}" y="{96 + y * 6}" width="6" height="6" fill="{color}"/>')

text(32, 212, "LANGUAGE INVENTORY", 13, "#a978ff", 'letter-spacing="2"')
x = 32
for i, (name, pct, color) in enumerate(langs):
    w = 836 * pct / 100
    s.append(f'<rect x="{x:.1f}" y="226" width="{max(w - 3, 2):.1f}" height="22" fill="{color}"/>')
    x += w
    s.append(f'<rect x="{32 + i * 170}" y="262" width="12" height="12" fill="{color}"/>')
    text(52 + i * 170, 273, f"{name} {pct:.0f}%", 13, "#c9d1d9")

text(32, 322, "WORLD MAP", 13, "#a978ff", 'letter-spacing="2"')
text(868, 322, "one block per day", extra='text-anchor="end"')
shade = {"NONE": "#161b22", "FIRST_QUARTILE": "#3b2a63", "SECOND_QUARTILE": "#5b3f99",
         "THIRD_QUARTILE": "#8257d6", "FOURTH_QUARTILE": "#a978ff"}
for wk, week in enumerate(weeks):
    for d in week["contributionDays"]:
        level = d["contributionLevel"]
        glow = ' class="g"' if level == "FOURTH_QUARTILE" else ""
        s.append(f'<rect{glow} x="{32 + wk * 15.8:.1f}" y="{340 + d["weekday"] * 16}" width="13" height="13" rx="2" fill="{shade[level]}"/>')

def month(d):
    return date.fromisoformat(d["date"]).strftime("%b %Y")

text(32, 485, month(days[0]))
text(868, 485, month(days[-1]), extra='text-anchor="end"')
text(450, 515, "&gt; refreshes daily", extra='text-anchor="middle"')
s.append("</svg>")

os.makedirs("assets", exist_ok=True)
open("assets/stats.svg", "w").write("".join(s))
