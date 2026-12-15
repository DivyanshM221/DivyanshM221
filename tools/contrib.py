"""Contribution heatmap for the profile README (paper panel, lime scale).

Local:   python -I tools/contrib.py [outdir]        (uses `gh api graphql`)
Action:  GITHUB_TOKEN=... GH_USER=DivyanshM221 python tools/contrib.py profile-readme/assets
"""
import datetime as dt, json, os, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
from build import text, measure, write, W, INK, PAPER, LIME

USER = os.environ.get("GH_USER", "DivyanshM221")
QUERY = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
         "weeks{contributionDays{date contributionCount}}}}}}")


def fetch():
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req = urllib.request.Request("https://api.github.com/graphql", method="POST",
                                     data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
                                     headers={"Authorization": f"bearer {tok}", "User-Agent": "profile-readme-builder"})
        d = json.load(urllib.request.urlopen(req))
    else:
        out = subprocess.check_output(["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"u={USER}"],
                                      env={**os.environ, "GH_TOKEN": os.environ.get("GH_TOKEN") or subprocess.check_output(["gh", "auth", "token", "--user", USER]).decode().strip()})
        d = json.loads(out)
    return d["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def streaks(days):
    best = cur = run = 0
    for d in days:
        run = run + 1 if d[1] > 0 else 0
        best = max(best, run)
    # current streak: allow today to be empty
    i = len(days) - 1
    if days and days[i][1] == 0: i -= 1
    while i >= 0 and days[i][1] > 0: cur += 1; i -= 1
    return best, cur


def render(cal, outdir):
    B.OUT = outdir; os.makedirs(outdir, exist_ok=True)
    weeks = [[(x["date"], x["contributionCount"]) for x in w["contributionDays"]] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    total = cal["totalContributions"]
    active = sum(1 for d in days if d[1] > 0)
    best_day = max(d[1] for d in days)
    longest, current = streaks(days)
    nz = sorted(d[1] for d in days if d[1] > 0)
    q = [nz[int(len(nz) * f)] if nz else 1 for f in (0.25, 0.5, 0.75)]

    def level(n):
        if n == 0: return 0
        return 1 + sum(n > t for t in q)
    colors = ["#ebe8de", "#e6f6a8", "#d3f066", LIME, INK]
    PADX, TOP = 28, 132
    cell, gap = 11, 3
    n = len(weeks); gw = n * (cell + gap) - gap
    ox = PADX + (W - 2 * PADX - gw) / 2
    H = TOP + 7 * (cell + gap) + 46
    css = ".c{animation:pop .5s ease-out both}@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}"
    b = f'<rect width="{W}" height="{H}" rx="14" fill="{PAPER}"/><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="#d9d6cc"/>'
    b += text(f"{total:,}", PADX, 80, "serif", 64, INK)
    b += text("CONTRIBUTIONS IN THE LAST YEAR", PADX + 2, 104, "mono", 10, "#5c5b57", 500, 1.8)
    stats = [("ACTIVE DAYS", str(active)), ("LONGEST STREAK", f"{longest}d"), ("CURRENT STREAK", f"{current}d"), ("BEST DAY", str(best_day))]
    x = W - PADX
    for lab, val in reversed(stats):
        w_ = max(measure(lab, "mono", 9, 500, 1.6), measure(val, "serif", 30))
        b += text(val, x, 80, "serif", 30, INK, anchor="end") + text(lab, x, 104, "mono", 9, "#5c5b57", 500, 1.6, "end")
        x -= w_ + 34
    last_m = None
    for wi, wk in enumerate(weeks):
        gx = ox + wi * (cell + gap)
        m = dt.date.fromisoformat(wk[0][0]).strftime("%b").upper()
        if m != last_m and wi < n - 2:
            b += text(m, gx, TOP - 10, "mono", 9, "#6b6a65", 500, 1.4); last_m = m
        for di, (date, cnt) in enumerate(wk):
            gy = TOP + di * (cell + gap)
            b += f'<rect class="c" style="animation-delay:{wi*0.012:.3f}s" x="{gx:.1f}" y="{gy}" width="{cell}" height="{cell}" rx="2.5" fill="{colors[level(cnt)]}"><title>{cnt} contributions on {date}</title></rect>'
    ly = H - 24
    b += text("LESS", W - PADX - 5 * 14 - 78, ly + 8, "mono", 9, "#6b6a65", 500, 1.4)
    for i, c in enumerate(colors):
        b += f'<rect x="{W - PADX - 5 * 14 - 34 + i * 14}" y="{ly}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>'
    b += text("MORE", W - PADX - 28 + 6, ly + 8, "mono", 9, "#6b6a65", 500, 1.4)
    b += text(f"UPDATED {dt.date.today().strftime('%d %b %Y').upper()}  ·  PRIVATE WORK INCLUDED", PADX, ly + 8, "mono", 9, "#6b6a65", 500, 1.4)
    write("contributions.svg", W, H, b, css)
    return dict(total=total, active=active, longest=longest, current=current, best=best_day)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(B.ROOT, "options", "B-paper-lime", "assets")
    print(render(fetch(), out))
