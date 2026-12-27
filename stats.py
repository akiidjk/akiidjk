"""Render stats-dark.svg and stats-light.svg into dist/. Needs an authenticated `gh`."""
import json, subprocess
from collections import Counter
from datetime import date
from pathlib import Path

USER = "akiidjk"
# Only the projects listed in the README: generated HTML in other repos would swamp the totals.
REPOS = """akiidjk/matrix-sdk-zig akiidjk/zatrix go-origo/origo akiidjk/zdiff akiidjk/ZES
ByteTheCookies/CookieFarm ByteTheCookies/DiscordCTFHelper akiidjk/adh akiidjk/Styx""".split()
THEMES = {
    "dark": dict(bg="#080808", fg="#E8E8E3", mu="#999999", ln="#2a2a2a", ac="#C4BBD6"),
    "light": dict(bg="#F6F6F2", fg="#080808", mu="#565656", ln="#C9C9C4", ac="#705C91"),
}
QUERY = """{ user(login: "%s") { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount } } } } }
  prs: search(type: ISSUE, query: "author:%s is:pr is:merged is:public") { issueCount } }""" % (USER, USER)


def gh(*args):
    return json.loads(subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout)


def top_languages(per_repo, n=5):
    total = Counter()
    for langs in per_repo:
        total.update(langs)
    return [(name, size / total.total()) for name, size in total.most_common(n)]


def render(c, total, prs, active, weeks, langs):
    sans = "font-family=\"Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\" font-weight=\"700\""
    o = []
    text = lambda x, y, s, size=18, fill=c["mu"], extra="": o.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>')
    for x, value, label in ((36, total, "contributions, last year"), (330, prs, "public PRs merged"), (590, active, "active days, last year")):
        text(x, 76, f"{value:,}", 50, c["fg"], sans + ' letter-spacing="-2"')
        text(x, 106, label, 16)
    o.append(f'<path d="M36 136H804" stroke="{c["ln"]}"/>')

    text(36, 174, "Contributions per week")
    base, height, step = 312, 96, 440 / len(weeks)
    peak = max(n for _, n in weeks) or 1
    for i, (_, n) in enumerate(weeks):
        h = n / peak * height
        o.append(f'<rect x="{36 + i * step:.1f}" y="{base - h:.1f}" width="{step - 2:.1f}" height="{h:.1f}" fill="{c["ac"]}"/>')
    o.append(f'<path d="M36 {base}.5H476" stroke="{c["ln"]}"/>')
    month = lambda d: date.fromisoformat(d).strftime("%b %Y")
    text(36, 338, month(weeks[0][0]), 16)
    text(256, 338, f"peak {peak:,}", 16, extra='text-anchor="middle"')
    text(476, 338, month(weeks[-1][0]), 16, extra='text-anchor="end"')

    text(530, 174, "Code in listed projects")
    for i, (name, share) in enumerate(langs):
        y = 206 + i * 33
        text(530, y, name, 16, c["fg"])
        text(804, y, f"{share:.0%}" if share >= .01 else "&lt;1%", 16, extra='text-anchor="end"')
        o.append(f'<rect x="530" y="{y + 7}" width="{max(2, share * 274):.1f}" height="5" fill="{c["ac"]}"/>')

    alt = f"{total:,} contributions and {active} active days in the last year, {prs} public pull requests merged. Languages: " + ", ".join(f"{n} {s:.0%}" for n, s in langs)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 368" role="img" aria-label="{alt}">'
            f'<rect x=".5" y=".5" width="839" height="367" fill="{c["bg"]}" stroke="{c["ln"]}"/>'
            f'<g font-family="\'JetBrains Mono\',ui-monospace,Menlo,Consolas,monospace">{"".join(o)}</g></svg>\n')


def main():
    data = gh("graphql", "-f", "query=" + QUERY)["data"]
    cal = data["user"]["contributionsCollection"]["contributionCalendar"]
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in cal["weeks"]]
    total = sum(days)
    if total != cal["totalContributions"]:
        print(f"::warning::GitHub reported {cal['totalContributions']} contributions. Using daily sum of {total}.")
    langs = top_languages(gh(f"repos/{r}/languages") for r in REPOS)
    Path("dist").mkdir(exist_ok=True)
    for name, colors in THEMES.items():
        svg = render(colors, total, data["prs"]["issueCount"], sum(n > 0 for n in days), weeks, langs)
        Path(f"dist/stats-{name}.svg").write_text(svg)


if __name__ == "__main__":
    assert top_languages([{"Go": 3}, {"Go": 3, "Zig": 2}]) == [("Go", .75), ("Zig", .25)]
    main()
