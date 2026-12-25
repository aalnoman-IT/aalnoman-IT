"""Draws the last 26 weeks of GitHub contributions as an animated SVG, light and dark.

The sun crosses the calendar and each working day lights up as it passes.
Usage: contributions.py OUT_DIR            reads the calendar from the GitHub API (GITHUB_TOKEN, LOGIN)
       contributions.py OUT_DIR days.json  reads [["2026-12-25", 4], ...] instead
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

WEEKS, STEP, SIZE, LEFT, TOP = 26, 42, 34, 56, 118
SUN = "#F0980E"
THEMES = {
    "light": ("#E9E6E0", "#D8D3C9", ["#F6D08A", "#F3B44B", "#F0980E", "#B96A00"]),
    "dark": ("#171614", "#2B2925", ["#5A3C0C", "#96610B", "#F0980E", "#FFC766"]),
}
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch():
    query = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionLevel}}}}}}"
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"l": os.environ["LOGIN"]}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(request, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], LEVELS[d["contributionLevel"]]) for w in weeks for d in w["contributionDays"]]


def draw(days, theme):
    paper, empty, ramp = THEMES[theme]
    days = [(dt.date.fromisoformat(d), level) for d, level in days]
    sunday = lambda d: d - dt.timedelta(days=(d.weekday() + 1) % 7)
    first = sunday(max(d for d, _ in days)) - dt.timedelta(weeks=WEEKS - 1)
    cells, delays = [], set()
    for day, level in days:
        week = (sunday(day) - first).days // 7
        if week < 0:
            continue
        x, y = LEFT + week * STEP, TOP + ((day.weekday() + 1) % 7) * STEP
        cells.append(f'<rect x="{x}" y="{y}" width="{SIZE}" height="{SIZE}" rx="8" fill="{empty}"/>')
        if level:
            delays.add(week)
            cells.append(f'<rect class="d w{week}" x="{x}" y="{y}" width="{SIZE}" height="{SIZE}" rx="8" fill="{ramp[level - 1]}"/>')
    # The sun takes 60% of a 12 s loop to cross; a day lights when the sun is above its week.
    timing = "".join(f".w{w}{{animation-delay:{w / (WEEKS - 1) * 7.2:.2f}s}}" for w in sorted(delays))
    end = LEFT + (WEEKS - 1) * STEP + SIZE // 2
    start = LEFT + SIZE // 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 440" role="img" aria-labelledby="t">
<title id="t">My GitHub contributions over the last {WEEKS} weeks</title>
<style>
.d{{transform-box:fill-box;transform-origin:center;animation:lit 12s both infinite}}
{timing}
.s{{animation:cross 12s linear infinite}}
@keyframes lit{{0%{{opacity:0;transform:scale(.2)}}4%{{opacity:1;transform:scale(1.25)}}7%,60%{{opacity:1;transform:none}}65%,100%{{opacity:0;transform:none}}}}
@keyframes cross{{0%{{transform:translateX({start - end}px);opacity:0}}3%,60%{{opacity:1}}60%{{transform:none}}64%,100%{{transform:none;opacity:0}}}}
@media(prefers-reduced-motion:reduce){{.d,.s{{animation:none}}}}
</style>
<rect width="1200" height="440" rx="16" fill="{paper}"/>
{"".join(cells)}
<circle class="s" cx="{end}" cy="62" r="30" fill="{SUN}"/>
</svg>
"""


if __name__ == "__main__":
    out = Path(sys.argv[1])
    days = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else fetch()
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out / f"contributions-{theme}.svg").write_text(draw(days, theme))
