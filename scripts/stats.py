"""Генерирует карточки статистики профиля в зелёном стиле."""
import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "HuySuyVCHay")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } } }
    }
  }
}"""

BG, BORDER, GREEN, TEXT, MUTED = "#0d1117", "#1f6f3a", "#39d353", "#c9d1d9", "#8b949e"
SHADES = ["#39d353", "#26a641", "#7ee787", "#006d32", "#0e4429"]
FONT = "'JetBrains Mono','Fira Code',Consolas,monospace"


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))["data"]["user"]


def frame(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
  <rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{BORDER}"/>
  <text x="22" y="34" font-size="14" fill="{GREEN}">$ <tspan fill="{TEXT}">{escape(title)}</tspan></text>
{body}
</svg>
'''


def stats_card(u):
    repos = u["repositories"]
    rows = [
        ("contributions", u["contributionsCollection"]["contributionCalendar"]["totalContributions"]),
        ("commits", u["contributionsCollection"]["totalCommitContributions"]),
        ("repos", repos["totalCount"]),
        ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("followers", u["followers"]["totalCount"]),
    ]
    body = ""
    for i, (k, v) in enumerate(rows):
        y = 70 + i * 26
        body += (f'  <text x="22" y="{y}" font-size="13" fill="{MUTED}">{k}</text>\n'
                 f'  <text x="178" y="{y}" font-size="13" fill="{MUTED}">=</text>\n'
                 f'  <text x="198" y="{y}" font-size="13" fill="{GREEN}" font-weight="700">{v}</text>\n')
    return frame(380, 200, "github --stats", body)


def langs_card(u):
    total = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            total[e["node"]["name"]] = total.get(e["node"]["name"], 0) + e["size"]
    top = sorted(total.items(), key=lambda x: -x[1])[:5]
    s = sum(v for _, v in top) or 1
    body, x = "", 22
    bar_w = 336
    for i, (name, v) in enumerate(top):
        w = bar_w * v / s
        body += f'  <rect x="{x:.1f}" y="52" width="{max(w-2,1):.1f}" height="10" rx="2" fill="{SHADES[i]}"/>\n'
        x += w
    for i, (name, v) in enumerate(top):
        y = 92 + i * 21
        body += (f'  <rect x="22" y="{y-10}" width="10" height="10" rx="2" fill="{SHADES[i]}"/>\n'
                 f'  <text x="42" y="{y}" font-size="13" fill="{TEXT}">{escape(name)}</text>\n'
                 f'  <text x="358" y="{y}" font-size="13" fill="{MUTED}" text-anchor="end">{100*v/s:.1f}%</text>\n')
    if not top:
        body += f'  <text x="22" y="92" font-size="13" fill="{MUTED}">пока пусто</text>\n'
    return frame(380, 200, "github --langs", body)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    u = json.load(open(os.environ["FAKE"])) if os.environ.get("FAKE") else fetch()
    open(f"{OUT}/stats.svg", "w").write(stats_card(u))
    open(f"{OUT}/langs.svg", "w").write(langs_card(u))
