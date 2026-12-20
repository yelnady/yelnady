"""Write assets/github-stats.svg from the GitHub GraphQL API.

Counts private repositories too (as numbers only, never names), which the public
github-readme-stats instance cannot do. Token: env GH_TOKEN, else `gh auth token`.
No third-party dependencies.
"""
import json, os, subprocess, sys, urllib.request
from html import escape
from pathlib import Path

QUERY = """
query {
  viewer {
    name login
    repositories(ownerAffiliations: OWNER, first: 100, isFork: false) {
      totalCount
      nodes { stargazerCount }
    }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions }
    }
  }
}
"""

def token() -> str:
    t = os.environ.get("GH_TOKEN", "").strip()
    if t:
        return t
    try:
        return subprocess.check_output(["gh", "auth", "token"], text=True).strip()
    except Exception:
        sys.exit("No GH_TOKEN and `gh auth token` failed.")

def fetch(tok: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY}).encode(),
        headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json",
                 "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        sys.exit(f"GraphQL errors: {body['errors']}")
    return body["data"]["viewer"]

def render(v: dict) -> str:
    cc = v["contributionsCollection"]
    stars = sum(n["stargazerCount"] for n in v["repositories"]["nodes"])
    rows = [
        ("Total stars earned", stars),
        ("Commits (last year)", cc["totalCommitContributions"]),
        ("Contributions (last year)", cc["contributionCalendar"]["totalContributions"]),
        ("Pull requests", v["pullRequests"]["totalCount"]),
        ("Issues", v["issues"]["totalCount"]),
        ("Repositories", v["repositories"]["totalCount"]),
    ]
    title = escape(f"{v['name'] or v['login']}'s GitHub Stats")
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="495" height="205" viewBox="0 0 495 205" role="img" aria-label="GitHub stats">',
        '<style>text{font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}'
        '.t{font-size:18px;font-weight:600;fill:#fff}.l{font-size:13px;fill:#c9cacc}'
        '.n{font-size:20px;font-weight:700;fill:#fff}</style>',
        '<rect x="0.5" y="0.5" width="494" height="204" rx="4.5" fill="#1d1f21" stroke="#e4e2e2"/>',
        f'<text class="t" x="25" y="35">{title}</text>',
    ]
    for i, (label, val) in enumerate(rows):
        x = 25 + (i // 3) * 235
        y = 80 + (i % 3) * 42
        out.append(f'<circle cx="{x+4}" cy="{y-6}" r="4" fill="#2bbc8a"/>')
        out.append(f'<text class="n" x="{x+18}" y="{y}">{val:,}</text>')
        out.append(f'<text class="l" x="{x+18}" y="{y+17}">{escape(label)}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    dest = Path(__file__).resolve().parent.parent / "assets" / "github-stats.svg"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(render(fetch(token())))
    print(f"wrote {dest}")
