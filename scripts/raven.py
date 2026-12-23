"""Draw the last year of GitHub contributions in Elucetic's colours, with one of
Odin's ravens flying over and collecting them.

    GITHUB_TOKEN=... python scripts/raven.py Sevdevs dist/raven.svg
"""
import json
import os
import sys
import urllib.request

COLOURS = {"NONE": "#1b1924", "FIRST_QUARTILE": "#3d2c94", "SECOND_QUARTILE": "#5a32f0",
           "THIRD_QUARTILE": "#8a6bff", "FOURTH_QUARTILE": "#cbbfff"}
STEP, SIZE, LEFT, TOP = 15, 11, 24, 52
SECONDS = 14

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    weekday contributionCount contributionLevel } } } } } }"""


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


def draw(calendar):
    weeks = calendar["weeks"]
    width, height = LEFT * 2 + STEP * len(weeks) - (STEP - SIZE), TOP + STEP * 7 + 18
    cells, stops = [], []
    for w, week in enumerate(weeks):
        days = sorted(week["contributionDays"], key=lambda d: d["weekday"])
        if w % 2:
            days.reverse()  # down one week, up the next: a smoother flight
        for d in days:
            x, y = LEFT + STEP * w, TOP + STEP * d["weekday"]
            cells.append((x, y, COLOURS[d["contributionLevel"]], d["contributionCount"] > 0))
            if d["contributionCount"] > 0:
                stops.append((x + SIZE / 2, y + SIZE / 2))

    mid = TOP + STEP * 3.5
    route = [(-30, mid)] + stops + [(width + 30, mid)]
    # Time per leg by distance, plus a little for each stop, then scaled to 4-90%.
    legs = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 + 14 for a, b in zip(route, route[1:])]
    total, at, times = sum(legs), 0.0, [4.0]
    for leg in legs:
        at += leg
        times.append(4 + 86 * at / total)
    fly = "".join(f"{t:.2f}%{{transform:translate({x:.1f}px,{y:.1f}px)}}" for (x, y), t in zip(route, times))
    css = [f"@keyframes fly{{0%{{transform:translate({route[0][0]}px,{mid}px)}}{fly}"
           f"100%{{transform:translate({route[-1][0]}px,{mid}px)}}}}"]
    out, n = [], 0
    for x, y, colour, active in cells:
        extra = ""
        if active:
            t = times[1 + n]
            css.append(f"@keyframes c{n}{{0%,{t:.2f}%{{fill:{colour}}}{min(t + .4, 95):.2f}%,96%{{fill:#1b1924}}100%{{fill:{colour}}}}}"
                       f".c{n}{{animation:c{n} {SECONDS}s linear infinite}}")
            extra = f' class="c{n}"'
            n += 1
        out.append(f'<rect{extra} x="{x}" y="{y}" width="{SIZE}" height="{SIZE}" rx="2.5" fill="{colour}"/>')
    total_text = f'{calendar["totalContributions"]} contributions in the last year'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{total_text}">
<style>
text{{font:600 13px ui-monospace,SFMono-Regular,Menlo,Consolas,"DejaVu Sans Mono",monospace;fill:#a9a5ba}}
.raven{{animation:fly {SECONDS}s linear infinite}}
.up{{animation:flap .5s steps(1) infinite}}.down{{opacity:0;animation:flap .5s steps(1) -.25s infinite}}
@keyframes flap{{0%{{opacity:1}}50%{{opacity:0}}}}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.raven{{display:none}}}}
</style>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="12" fill="#0d0b16" stroke="#322f40"/>
<text x="{LEFT}" y="31">{total_text}</text>
{"".join(out)}
<g class="raven"><g transform="scale(1.25)" fill="#f3f1fb" stroke="#0d0b16" stroke-width="1.2" stroke-linejoin="round">
<path class="up" d="M-15 1L-8-1C-7-8-10-13-14-16C-5-15 1-9 3-2C7-4 10-3 11-1L16 1L10 2C6 6-3 6-8 3Z"/>
<path class="down" d="M-15 1L-8-1C-4-3 0-3 3-2C7-4 10-3 11-1L16 1L10 2C8 4 5 5 2 5C0 10-5 14-12 15C-9 11-8 7-8 3Z"/>
</g></g>
</svg>
'''


if __name__ == "__main__":
    login, path = sys.argv[1:3]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(fetch(login)))
