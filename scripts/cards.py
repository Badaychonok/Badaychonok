"""Собирает карточки профиля (статистика, языки, проекты, активность) в пиксельном зелёном стиле."""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape

USER = os.environ.get("GH_USER", "HuySuyVCHay")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"
README = "README.md"
RAW = f"https://raw.githubusercontent.com/{USER}/{USER}/output"

BG, PANEL, BORDER, GREEN, LIGHT, TEXT, MUTED = "#0b0f0c", "#0f1a12", "#1f6f3a", "#39d353", "#7ee787", "#c9d1d9", "#8b949e"
SHADES = ["#39d353", "#26a641", "#7ee787", "#006d32", "#0e4429"]
FONT = "'JetBrains Mono','Fira Code',Consolas,monospace"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection { totalCommitContributions contributionCalendar { totalContributions } }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name description url stargazerCount pushedAt
        primaryLanguage { name }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}"""


def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
                                          "Content-Type": "application/json", "User-Agent": "profile-cards"})
    return json.load(urllib.request.urlopen(req))


def fetch():
    user = api("https://api.github.com/graphql", {"query": QUERY, "variables": {"login": USER}})["data"]["user"]
    events = api(f"https://api.github.com/users/{USER}/events/public?per_page=50")
    return user, events


def pixel_box(x, y, w, h, s=4, fill=PANEL, stroke=GREEN):
    """Прямоугольник со ступенчатыми (пиксельными) углами."""
    pts = [(x + 2*s, y), (x + w - 2*s, y), (x + w - 2*s, y + s), (x + w - s, y + s), (x + w - s, y + 2*s), (x + w, y + 2*s),
           (x + w, y + h - 2*s), (x + w - s, y + h - 2*s), (x + w - s, y + h - s), (x + w - 2*s, y + h - s), (x + w - 2*s, y + h),
           (x + 2*s, y + h), (x + 2*s, y + h - s), (x + s, y + h - s), (x + s, y + h - 2*s), (x, y + h - 2*s),
           (x, y + 2*s), (x + s, y + 2*s), (x + s, y + s), (x + 2*s, y + s)]
    p = " ".join(f"{a},{b}" for a, b in pts)
    return f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{s}" stroke-linejoin="miter"/>'


def card(w, h, title, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
  <defs><filter id="g"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
  {pixel_box(2, 2, w - 4, h - 4, fill=BG, stroke=BORDER)}
  {pixel_box(10, 10, w - 20, 34, s=2, fill=PANEL, stroke=BORDER)}
  <rect x="22" y="22" width="10" height="10" fill="{GREEN}" filter="url(#g)"/>
  <text x="42" y="32" font-size="13" fill="{LIGHT}" font-weight="700" letter-spacing="1">{escape(title)}</text>
{body}
</svg>
'''


def bar(x, y, w, frac, h=12, color=GREEN):
    cells = int(w // 8)
    on = round(cells * max(0, min(frac, 1)))
    return "".join(f'<rect x="{x + i*8}" y="{y}" width="6" height="{h}" fill="{color if i < on else "#16261a"}"/>'
                   for i in range(cells))


def stats_card(u):
    repos = u["repositories"]
    contrib = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    lvl, xp = contrib // 25 + 1, contrib % 25
    rows = [("commits", u["contributionsCollection"]["totalCommitContributions"]),
            ("repos", repos["totalCount"]),
            ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
            ("followers", u["followers"]["totalCount"])]
    body = (f'  <text x="22" y="76" font-size="13" fill="{TEXT}">LVL <tspan fill="{GREEN}" font-weight="700" font-size="18">{lvl}</tspan></text>\n'
            f'  <text x="358" y="76" font-size="11" fill="{MUTED}" text-anchor="end">XP {xp}/25</text>\n'
            f'  {bar(22, 86, 340, xp / 25)}\n')
    for i, (k, v) in enumerate(rows):
        x, y = 22 + (i % 2) * 180, 134 + (i // 2) * 28
        body += (f'  <text x="{x}" y="{y}" font-size="13" fill="{MUTED}">{k}</text>\n'
                 f'  <text x="{x + 150}" y="{y}" font-size="14" fill="{GREEN}" font-weight="700" text-anchor="end">{v}</text>\n')
    body += f'  <text x="22" y="200" font-size="11" fill="{MUTED}">+{contrib} contributions за год</text>\n'
    return card(380, 220, "STATS", body)


def langs_card(u):
    total = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            total[e["node"]["name"]] = total.get(e["node"]["name"], 0) + e["size"]
    top = sorted(total.items(), key=lambda x: -x[1])[:5]
    s = sum(v for _, v in top) or 1
    body = ""
    for i, (name, v) in enumerate(top):
        y = 74 + i * 29
        body += (f'  <text x="22" y="{y}" font-size="13" fill="{TEXT}">{escape(name)}</text>\n'
                 f'  <text x="358" y="{y}" font-size="12" fill="{MUTED}" text-anchor="end">{100*v/s:.0f}%</text>\n'
                 f'  {bar(22, y + 6, 340, v / s, h=6, color=SHADES[i])}\n')
    if not top:
        body += f'  <text x="22" y="80" font-size="13" fill="{MUTED}">пока пусто</text>\n'
    return card(380, 220, "LANGUAGES", body)


def wrap(text, n):
    lines, cur = [], ""
    for w in (text or "").split():
        if cur and len(cur) + len(w) + 1 > n:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    if len(lines) > 2:
        lines = lines[:2]
        lines[1] = lines[1][: n - 1] + "…"
    return [l[:n] for l in lines]


def ago(iso):
    d = (datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))).days
    return "сегодня" if d == 0 else f"{d} дн. назад" if d < 30 else f"{d // 30} мес. назад"


def project_card(r):
    body = ""
    for i, line in enumerate(wrap(r["description"] or "без описания", 44)):
        body += f'  <text x="22" y="{72 + i*18}" font-size="12" fill="{MUTED}">{escape(line)}</text>\n'
    lang = (r["primaryLanguage"] or {}).get("name", "—")
    body += (f'  <rect x="22" y="116" width="8" height="8" fill="{GREEN}"/>\n'
             f'  <text x="36" y="124" font-size="12" fill="{TEXT}">{escape(lang)}</text>\n'
             f'  <text x="190" y="124" font-size="12" fill="{TEXT}">★ {r["stargazerCount"]}</text>\n'
             f'  <text x="358" y="124" font-size="11" fill="{MUTED}" text-anchor="end">{ago(r["pushedAt"])}</text>\n')
    return card(380, 146, r["name"][:34], body)


def activity_card(events):
    verbs = {"PushEvent": "push", "CreateEvent": "create", "WatchEvent": "star", "ForkEvent": "fork",
             "IssuesEvent": "issue", "PullRequestEvent": "pr", "ReleaseEvent": "release", "PublicEvent": "public"}
    lines, seen = [], set()
    for e in events:
        if e["type"] not in verbs:
            continue
        repo = e["repo"]["name"].split("/")[-1]
        extra = ""
        if e["type"] == "PushEvent":
            n = e["payload"].get("size") or len(e["payload"].get("commits", [])) or 1
            extra = f"{n} commit" + ("s" if n > 1 else "")
        elif e["type"] == "CreateEvent":
            extra = e["payload"].get("ref_type", "")
        key = (verbs[e["type"]], repo, e["created_at"][:10])
        if key in seen:
            continue
        seen.add(key)
        lines.append((e["created_at"][:10], verbs[e["type"]], repo, extra))
        if len(lines) == 6:
            break
    body = ""
    for i, (d, verb, repo, extra) in enumerate(lines):
        y = 74 + i * 24
        body += (f'  <text x="22" y="{y}" font-size="12" fill="{MUTED}">[{d}]</text>\n'
                 f'  <text x="132" y="{y}" font-size="12" fill="{GREEN}" font-weight="700">{verb}</text>\n'
                 f'  <text x="202" y="{y}" font-size="12" fill="{TEXT}">{escape(repo[:40])}</text>\n'
                 f'  <text x="758" y="{y}" font-size="11" fill="{MUTED}" text-anchor="end">{escape(extra)}</text>\n')
    if not lines:
        body += f'  <text x="22" y="74" font-size="12" fill="{MUTED}">тишина... скоро что-то будет</text>\n'
    h = 74 + max(len(lines), 1) * 24
    body += (f'  <rect x="22" y="{h - 14}" width="8" height="14" fill="{GREEN}">'
             f'<animate attributeName="opacity" values="1;1;0;0" dur="1s" repeatCount="indefinite"/></rect>\n')
    return card(780, h + 14, "LATEST ACTIVITY", body)


def update_readme(projects):
    if not os.path.exists(README):
        return
    cells = "\n".join(f'  <a href="{r["url"]}"><img src="{RAW}/project-{i}.svg" width="49%"></a>'
                      for i, r in enumerate(projects))
    block = f"<!-- projects:start -->\n<p>\n{cells}\n</p>\n<!-- projects:end -->"
    text = open(README, encoding="utf-8").read()
    new = re.sub(r"<!-- projects:start -->.*?<!-- projects:end -->", lambda _: block, text, flags=re.S)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if os.environ.get("FAKE"):
        data = json.load(open(os.environ["FAKE"]))
        u, events = data["user"], data["events"]
    else:
        u, events = fetch()
    open(f"{OUT}/stats.svg", "w").write(stats_card(u))
    open(f"{OUT}/langs.svg", "w").write(langs_card(u))
    open(f"{OUT}/activity.svg", "w").write(activity_card(events))
    projects = [r for r in u["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    projects = sorted(projects, key=lambda r: (bool(r["description"]), r["stargazerCount"], r["pushedAt"]), reverse=True)[:4]
    for i, r in enumerate(projects):
        open(f"{OUT}/project-{i}.svg", "w").write(project_card(r))
    update_readme(projects)
