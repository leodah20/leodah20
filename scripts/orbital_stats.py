"""Render GitHub profile assets from its public contribution calendar."""

import argparse
from datetime import date, datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import urllib.request

ASSETS = Path(__file__).resolve().parents[1] / "assets"
QUERY = """
query($login:String!) {
  user(login:$login) {
    repositories(privacy:PUBLIC,ownerAffiliations:[OWNER]) { totalCount }
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""
MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
STYLES = """
:root{color:#5c4283}
.label{fill:currentColor;font:500 14px system-ui,sans-serif}
.key{fill:currentColor;font:600 14px system-ui,sans-serif}
.value{fill:#53298e;font:700 32px system-ui,sans-serif}
.line,.l0{stroke:#835bad55}
.l0{fill:none}
.l1{fill:#ad92d7}.l2{fill:#986cd1}.l3{fill:#8350c2}.l4{fill:#602fa7}
.orbit{transform-origin:795px 101px;animation:orbital 4.8s cubic-bezier(.2,.65,.22,1) both}
@keyframes orbital{from{transform:rotate(-17deg)}to{transform:rotate(-8deg)}}
@media(prefers-color-scheme:dark){
  :root{color:#d7c6f0}
  .value{fill:#d7baff}
  .line,.l0{stroke:#a883de55}
  .l1{fill:#5c4686}.l2{fill:#8258b8}.l3{fill:#ad7aea}.l4{fill:#d8b7ff}
}
@media(prefers-reduced-motion:reduce){.orbit{animation:none;transform:rotate(-8deg)}}
"""


def read_public_profile(username, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": username}}).encode(),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "perfil-orbital",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as response:
        result = json.load(response)
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise ValueError("O GitHub não retornou os dados públicos do perfil.")
    user = result["data"]["user"]
    return (user["contributionsCollection"]["contributionCalendar"],
            user["repositories"]["totalCount"], user["followers"]["totalCount"])


def start(height, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}"'
            ' role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>'
            f'<style>{STYLES}</style>')


def heatmap(calendar):
    weeks = calendar["weeks"][-54:]
    if not weeks:
        raise ValueError("Calendário vazio; preserve o anterior.")
    max_count = max(day["contributionCount"] for week in weeks for day in week["contributionDays"])
    total = calendar["totalContributions"]
    pieces = [start(237, "Calendário de contribuições", f"{total} contribuições nos últimos doze meses."),
              '<defs><linearGradient id="ring"><stop stop-color="#9764eb" stop-opacity="0"/><stop offset=".68" stop-color="#ad78e9" stop-opacity=".30"/><stop offset="1" stop-color="#62bdc0" stop-opacity="0"/></linearGradient></defs>',
              '<g class="orbit" stroke="url(#ring)" fill="none" aria-hidden="true"><ellipse cx="795" cy="101" rx="182" ry="47"/><ellipse cx="795" cy="101" rx="200" ry="56"/><ellipse cx="795" cy="101" rx="217" ry="64"/></g>']
    last_month_at = -4
    for wi, week in enumerate(weeks):
        x = 57 + wi * 16
        for index, day in enumerate(week["contributionDays"]):
            day_date = date.fromisoformat(day["date"])
            if index == 0 and day_date.day <= 7 and wi - last_month_at >= 3 and wi < len(weeks) - 1:
                pieces.append(f'<text class="label" x="{x}" y="27">{MONTHS[day_date.month - 1]}</text>')
                last_month_at = wi
            count = max(0, int(day["contributionCount"]))
            level = min(4, max(1, (count * 4 + max_count - 1) // max_count)) if count else 0
            y = 44 + ((day_date.weekday() + 1) % 7) * 20
            pieces.append(f'<rect class="l{level}" x="{x}" y="{y}" width="12" height="12"><title>{day_date:%d/%m/%Y}: {count}</title></rect>')
    for text, y in (("seg", 75), ("qua", 115), ("sex", 155)):
        pieces.append(f'<text class="label" x="22" y="{y}">{text}</text>')
    pieces.append(f'<text class="key" x="57" y="207">{total} contribuições nos últimos 12 meses</text>')
    pieces.append('<text class="label" x="698" y="207">Menos</text>')
    for level in range(5):
        pieces.append(f'<rect class="l{level}" x="{751 + level * 17}" y="195" width="12" height="12"/>')
    pieces.append('<text class="label" x="843" y="207">Mais</text>')
    pieces.append("</svg>\n")
    return "".join(pieces)


def tracker(calendar, repos, followers):
    fields = (("Repositórios públicos", repos), ("Seguidores", followers), ("Contribuições em 12 meses", calendar["totalContributions"]))
    pieces = [start(119, "Resumo da atividade", ", ".join(f"{name}: {value}" for name, value in fields)),
              '<path class="line" d="M30 15H930M30 104H930M334 28v59M642 28v59" fill="none"/>']
    for column, (label, value) in enumerate(fields):
        x = 47 + column * 308
        pieces.append(f'<text x="{x}" y="52" class="label">{label}</text><text class="value" x="{x}" y="88">{int(value)}</text>')
    return "".join(pieces) + "</svg>\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default="leodah20")
    parser.add_argument("--calendar-json", type=Path, help="Usa um calendário já publicado, sem nova consulta.")
    parser.add_argument("--public-repos", type=int, default=0)
    parser.add_argument("--followers", type=int, default=0)
    args = parser.parse_args()
    if args.calendar_json:
        calendar = json.loads(args.calendar_json.read_text(encoding="utf-8"))
        repos, followers = args.public_repos, args.followers
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            parser.error("Configure GITHUB_TOKEN ou passe um calendário publicado.")
        calendar, repos, followers = read_public_profile(args.username, token)
    images = {"contrib-orbital.svg": heatmap(calendar), "activity-orbital.svg": tracker(calendar, repos, followers)}
    for name, svg in images.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
