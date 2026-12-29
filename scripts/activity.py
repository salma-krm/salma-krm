"""Génère activity.svg : graphique « Activity overview » (commits, PR, issues, reviews).

Usage : GH_TOKEN=... python3 scripts/activity.py <login> <fichier.svg>
"""
import json
import os
import sys
import urllib.request

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  totalCommitContributions totalIssueContributions
  totalPullRequestContributions totalPullRequestReviewContributions } } }"""


def fetch(login: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        c = json.load(r)["data"]["user"]["contributionsCollection"]
    return {
        "commits": c["totalCommitContributions"],
        "issues": c["totalIssueContributions"],
        "prs": c["totalPullRequestContributions"],
        "reviews": c["totalPullRequestReviewContributions"],
    }


def pct(values: dict) -> dict:
    total = sum(values.values())
    return {k: (round(v * 100 / total) if total else 0) for k, v in values.items()}


def svg(p: dict) -> str:
    cx, cy, r = 260, 170, 110
    # Longueur de chaque branche, avec un minimum visible si > 0.
    def ln(v):
        return 0 if v == 0 else max(10, r * v / 100)

    top, right = (cx, cy - ln(p["reviews"])), (cx + ln(p["issues"]), cy)
    bottom, left = (cx, cy + ln(p["prs"])), (cx - ln(p["commits"]), cy)
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (top, right, bottom, left))
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#0d1117" stroke="#7ee787" stroke-width="2.5"/>'
        for x, y in (top, right, bottom, left)
    )
    label = 'font-family="system-ui,-apple-system,Segoe UI,sans-serif" font-size="15" fill="#8b949e" text-anchor="middle"'

    def two(x, y, value, name):
        return (f'<text x="{x}" y="{y}" {label}>{value}%</text>'
                f'<text x="{x}" y="{y + 20}" {label}>{name}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="520" height="340" viewBox="0 0 520 340">
  <style>
    .shape {{ transform-origin: {cx}px {cy}px; animation: grow 1.2s ease-out both; }}
    @keyframes grow {{ from {{ transform: scale(0); opacity: 0 }} to {{ transform: scale(1); opacity: 1 }} }}
  </style>
  <rect width="520" height="340" rx="12" fill="#0d1117"/>
  <g stroke="#3fb950" stroke-width="2.5" stroke-linecap="round">
    <line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy + r}"/>
    <line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}"/>
  </g>
  <g class="shape">
    <polygon points="{pts}" fill="#3fb950" fill-opacity=".35" stroke="#7ee787" stroke-width="3" stroke-linejoin="round"/>
    {dots}
  </g>
  {two(cx, cy - r - 30, p["reviews"], "Code review")}
  {two(cx + r + 60, cy - 4, p["issues"], "Issues")}
  {two(cx, cy + r + 24, p["prs"], "Pull requests")}
  {two(cx - r - 60, cy - 4, p["commits"], "Commits")}
</svg>
"""


if __name__ == "__main__":
    login, out = sys.argv[1], sys.argv[2]
    values = fetch(login)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg(pct(values)))
    print(values)
