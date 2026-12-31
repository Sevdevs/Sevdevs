"""Draw the last year of GitHub contributions as a night sky: every day is a star,
busy days shine brighter, and a line connects the ones close together in time.

    GITHUB_TOKEN=... python scripts/commits.py Sevdevs dist/commits.svg

Text is drawn as outlines (GitHub does not load fonts in images), from the
letters stored in scripts/letters.json.
"""
import datetime
import json
import os
import random
import sys
import urllib.request

W, H, LEFT, TOP, STEP = 840, 262, 40, 112, 14.6
SECONDS = 16
HERE = os.path.dirname(os.path.abspath(__file__))
LETTERS = json.load(open(os.path.join(HERE, "letters.json"), encoding="utf-8"))

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date weekday contributionCount } } } } } }"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(f"GitHub said: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def text(x, y, words, weight, size, fill):
    """Outlined text; returns the drawing and where it ends."""
    face, out, k = LETTERS[weight], [], size / 1000
    for ch in words:
        advance, path = face[ch]
        if path:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f})" d="{path}"/>')
        x += advance * k
    return f'<g fill="{fill}">{"".join(out)}</g>', x


def draw(calendar):
    weeks, total = calendar["weeks"], calendar["totalContributions"]
    days = [(w, d) for w, week in enumerate(weeks) for d in week["contributionDays"]]
    most = max([d["contributionCount"] for _, d in days] + [1])
    at = lambda w, d: (LEFT + STEP * w, TOP + STEP * d["weekday"])
    strength = lambda n: (n / most) ** .4  # one very busy day must not hide the others

    busy = sum(any(d["contributionCount"] for d in week["contributionDays"]) for week in weeks) / max(len(weeks), 1)

    # A curtain of light above every week with work in it, taller for more work.
    curtains, months, seen = [], [], None
    for w, week in enumerate(weeks):
        n = sum(d["contributionCount"] for d in week["contributionDays"])
        if n:
            s, x = min(strength(n), 1), LEFT + STEP * w
            tall = 70 + 130 * s
            curtains.append(f'<rect class="k{w % 3}" x="{x - 17:.1f}" y="{TOP + 104 - tall:.0f}" width="34" height="{tall:.0f}" fill="url(#k{w % 2})" opacity="{.4 + .5 * s:.2f}"/>')
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != seen and w < len(weeks) - 2:
            if seen is not None or first.day <= 7:
                months.append(text(LEFT - 4 + STEP * w, TOP + 124, first.strftime("%b"), "600", 12, "#9C8FCB")[0])
            seen = first.month

    active = [(at(w, d), d["contributionCount"]) for w, d in days if d["contributionCount"]]
    dates = [datetime.date.fromisoformat(d["date"]) for _, d in days if d["contributionCount"]]
    joined = [(b - a).days <= 14 for a, b in zip(dates, dates[1:])]  # no line across quiet weeks
    times = [4 + 40 * i / max(len(active) - 1, 1) for i in range(len(active))]

    css, stars = [], []
    for i, ((x, y), n) in enumerate(active):
        s, t = strength(n), times[i]
        css.append(f"@keyframes s{i}{{0%,{t:.1f}%{{opacity:.25;transform:scale(.45)}}{t + 1.6:.1f}%{{opacity:1;transform:scale(1.7)}}{t + 4:.1f}%,94%{{opacity:1;transform:scale(1)}}100%{{opacity:.25;transform:scale(.45)}}}}"
                   f".s{i}{{transform-origin:{x:.1f}px {y:.1f}px;animation:s{i} {SECONDS}s ease-out infinite}}")
        stars.append(f'<g class="s{i}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{7 + 9 * s:.1f}" fill="url(#g)"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3 + (2.8 - busy) * s:.1f}" fill="{"#fff" if s > .5 else "#CFC4FF"}"/></g>')
    line = []
    for i, ok in enumerate(joined):
        if not ok:
            continue
        (x, y), (u, v) = active[i][0], active[i + 1][0]
        css.append(f"@keyframes l{i}{{0%,{times[i]:.1f}%{{stroke-dashoffset:1;opacity:1}}{times[i + 1]:.1f}%,94%{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}}}"
                   f".l{i}{{animation:l{i} {SECONDS}s linear infinite}}")
        line.append(f'<path class="l{i}" pathLength="1" d="M{x:.1f} {y:.1f}L{u:.1f} {v:.1f}"/>')

    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3"/>' for (w, d) in days if not d["contributionCount"] for x, y in [at(w, d)])
    sky = random.Random(5)
    far = "".join(f'<circle cx="{sky.uniform(8, W - 8):.0f}" cy="{sky.uniform(8, TOP - 16):.0f}" r="{sky.choice([.6, .8, 1.1])}"/>' for _ in range(46))
    number, end = text(LEFT - 4, 62, f"{total:,}", "800", 46, "#fff")
    what = f'contribution{"" if total == 1 else "s"} in the last year'
    words, _ = text(end + 12, 62, what, "600", 19, "#CFC4FF")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total:,} {what}">
<style>
@keyframes sway{{0%,100%{{transform:translateX(-5px)}}50%{{transform:translateX(6px)}}}}
.k0{{animation:sway 9s ease-in-out infinite}}.k1{{animation:sway 12s ease-in-out -4s infinite}}.k2{{animation:sway 15s ease-in-out -7s infinite}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<linearGradient id="k0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6D4AFF" stop-opacity="0"/><stop offset=".6" stop-color="#7C5CFF"/><stop offset="1" stop-color="#B14CFF" stop-opacity="0"/></linearGradient>
<linearGradient id="k1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4C6BFF" stop-opacity="0"/><stop offset=".6" stop-color="#5B6CFF"/><stop offset="1" stop-color="#6D4AFF" stop-opacity="0"/></linearGradient>
<radialGradient id="g"><stop offset="0" stop-color="#B9A6FF" stop-opacity=".75"/><stop offset="1" stop-color="#9B80FF" stop-opacity="0"/></radialGradient>
<filter id="b" filterUnits="userSpaceOnUse" x="-60" y="-60" width="{W + 120}" height="{H + 120}"><feGaussianBlur stdDeviation="9 5"/></filter>
<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>
</defs>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0B0914"/>
<g fill="#CFC4FF" opacity=".55">{far}</g>
<g filter="url(#b)" opacity="{1 - .55 * busy:.2f}">{"".join(curtains)}</g>
<g fill="#4A3E80">{dots}</g>
<g fill="none" stroke="#7CE3B1" stroke-width="{1.6 - .7 * busy:.1f}" stroke-dasharray="1" stroke-opacity="{.9 - .45 * busy:.2f}">{"".join(line)}</g>{"".join(stars)}
{number}{words}{"".join(months)}</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="15.5" fill="none" stroke="#2C2350"/>
</svg>
'''


if __name__ == "__main__":
    login, path = sys.argv[1:3]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(fetch(login)))
