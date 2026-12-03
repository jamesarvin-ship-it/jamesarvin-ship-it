#!/usr/bin/env python3
"""Redraw the monthly GitHub contributions graphic from GitHub's own numbers."""
import datetime as dt, json, os, urllib.request

LOGIN = "jamesarvin-ship-it"
# Permanent, fixed figures: commits GitHub can never count because a broken local git
# setting signed them "t@t" (unique commits, counted once on 3 December 2026).
# They are never attributed by GitHub, so adding them cannot double count.
PERMANENT = {2026: {10: 1404, 11: 7229, 12: 784}}
F = "#fc3b03"
THEMES = {"light": dict(bg="#dad9e1", bd="#c9c8d3", fg="#0f0e15", mu="#46445a"),
          "dark": dict(bg="#0f0e15", bd="#2c2b38", fg="#ecebf2", mu="#a5a3b3")}
today = dt.datetime.now(dt.timezone(dt.timedelta(hours=10))).date()  # Brisbane
query = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions
weeks{contributionDays{date contributionCount}}}}}}"""
body = json.dumps({"query": query, "variables": {"login": LOGIN,
    "from": f"{today.year}-01-01T00:00:00Z", "to": f"{today.isoformat()}T23:59:59Z"}}).encode()
req = urllib.request.Request("https://api.github.com/graphql", body,
    {"Authorization": "bearer " + os.environ["GH_TOKEN"], "User-Agent": "profile-graph"})
reply = json.load(urllib.request.urlopen(req, timeout=60))
cal = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]
        if d["date"].startswith(str(today.year)) and d["date"] <= today.isoformat()]
total = sum(d["contributionCount"] for d in days)
if total == 0 or (today.year == 2026 and total < 10000):
    raise SystemExit("GitHub returned no contributions; keeping the old graphic")
months = [sum(d["contributionCount"] for d in days if int(d["date"][5:7]) == m)
          for m in range(1, today.month + 1)]
active = sum(d["contributionCount"] > 0 for d in days)
extra = [PERMANENT.get(today.year, {}).get(m, 0) for m in range(1, today.month + 1)]
both = [a + b for a, b in zip(months, extra)]
added = sum(extra)
top = max(both)
names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

for mode, t in THEMES.items():
    b = (f"<text x='24' y='36' font-size='19' font-weight='700' fill='{t['fg']}'>Contributions and commits per month, {today.year}</text>"
         f"<text x='976' y='36' font-size='14' text-anchor='end' fill='{t['mu']}'>{total + added:,} in total · updated {today.day} {names[today.month-1]}</text>")
    for i in range(5):
        b += f"<path d='M34 {300-i*55}H958l18-12' fill='none' stroke='{t['mu']}' stroke-opacity='.22' stroke-dasharray='3 5'/>"
    for i, name in enumerate(names):
        x = 46 + i * 77
        b += f"<text x='{x+22}' y='322' font-size='13' text-anchor='middle' fill='{t['mu']}'>{name}</text>"
        if i >= len(months):
            continue
        h = max(3, both[i] / top * 205); y = 300 - h
        eh = extra[i] / top * 205
        b += (f"<g class='bar' style='animation-delay:{i*.09:.2f}s;transform-origin:{x}px 300px'>"
              f"<rect x='{x}' y='{y:.1f}' width='44' height='{h:.1f}' fill='{F}'/>"
              f"<rect x='{x}' y='{y:.1f}' width='44' height='{eh:.1f}' fill='#9c2402'/>"
              f"<path d='M{x+44} {y:.1f}l16-11V289L{x+44} 300z' fill='#9c2402'/>"
              f"<path d='M{x} {y:.1f}l16-11h44l-16 11z' fill='#ff8a5e'/></g>"
              f"<text x='{x+30}' y='{y-18:.1f}' font-size='13' text-anchor='middle' fill='{t['fg']}'>{both[i]:,}</text>")
    if added:
        b += (f"<rect x='24' y='50' width='11' height='11' rx='2' fill='{F}'/>"
              f"<text x='41' y='60' font-size='13' fill='{t['mu']}'>Counted by GitHub: {total:,}, synced daily</text>"
              f"<rect x='330' y='50' width='11' height='11' rx='2' fill='#9c2402'/>"
              f"<text x='347' y='60' font-size='13' fill='{t['mu']}'>Added permanently: {added:,} commits GitHub cannot attribute</text>")
    css = ("@keyframes gr{0%{transform:scaleY(.04)}16%,100%{transform:scaleY(1)}}"
           ".bar{animation:gr 9s cubic-bezier(.2,.8,.2,1) infinite backwards}"
           "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    with open(f"assets/contributions-{mode}.svg", "w") as out:
        out.write(f"<svg xmlns='http://www.w3.org/2000/svg' width='1000' height='340' viewBox='0 0 1000 340' font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'>"
                  f"<style>{css}</style><rect width='1000' height='340' rx='12' fill='{t['bg']}' stroke='{t['bd']}'/>{b}</svg>")
print(total, added, total + added, both)
