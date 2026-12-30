#!/usr/bin/env python3
"""Draws the profile's pixel-art SVGs. No dependencies.
Heatmap idea after KokonutUI's Activity Terrain (MIT, @dorianbaffier)."""
import datetime as dt, json, math, os, random, urllib.request
from pathlib import Path

USER = "omkarnub"
OUT = Path(__file__).resolve().parent.parent / "assets"
BG, PANEL, LINE = "#0a0a0a", "#141414", "#333333"
WHITE, DIM, CYAN, PINK, GOLD, PURPLE = "#f5f5f0", "#8a8a85", "#b6ff3b", "#ff7a1a", "#ffd23f", "#a3a3a3"
W = 900

# 5x7 pixel font, one hex number per row
F = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", """
0E11111F111111 1E11111E11111E 0E11101010110E 1E11111111111E 1F10101E10101F 1F10101E101010 0E11101713110F
1111111F111111 0E04040404040E 0702020202120C 11121418141211 1010101010101F 111B1515111111 11191513111111
0E11111111110E 1E11111E101010 0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E
11111111110A04 1111111515150A 11110A040A1111 11110A04040404 1F01020408101F
0E11131519110E 040C040404040E 0E11010204081F 1F02040201110E 02060A121F0202 1F101E0101110E 0608101E11110E
1F010204080808 0E11110E11110E 0E11110F01020C""".split()))
F.update({" ": "00000000000000", ".": "00000000000C0C", ",": "00000000000C08", ":": "000C0C000C0C00",
          "-": "0000001F000000", "+": "0004041F040400", "/": "00010204081000", "!": "04040404040004",
          ">": "08040201020408", "'": "04040000000000", "_": "0000000000001F", "&": "0C12140815120D"})

def text_width(s, px): return (len(s) * 6 - 1) * px

def text(s, x, y, px, fill, anchor="start"):
    if anchor == "middle": x -= text_width(s, px) / 2
    if anchor == "end": x -= text_width(s, px)
    d = []
    for i, ch in enumerate(s.upper()):
        g = F.get(ch, F[" "])
        for r in range(7):
            bits = int(g[r*2:r*2+2], 16)
            for c in range(5):
                if bits >> (4 - c) & 1:
                    d.append(f"M{x+(i*6+c)*px:g} {y+r*px:g}h{px}v{px}h-{px}z")
    return f'<path fill="{fill}" d="{"".join(d)}"/>'

def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}">{extra}</rect>'

def panel(x, y, w, h, edge=LINE, fill=PANEL):
    """box with notched pixel corners"""
    return (rect(x+4, y, w-8, h, edge) + rect(x, y+4, w, h-8, edge) +
            rect(x+4, y+4, w-8, h-8, fill))

def blink(dur, begin=0):
    return f'<animate attributeName="opacity" values="1;0.15;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'

def svg(name, h, body, label):
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" '
        f'shape-rendering="crispEdges" role="img" aria-label="{label}">{panel(0,0,W,h,LINE,BG)}{body}</svg>')

def header():
    rnd, b = random.Random(4), []
    for _ in range(90):
        b.append(rect(rnd.randrange(8, W-12), rnd.randrange(8, 190), *[rnd.choice((2, 2, 4))]*2,
                      rnd.choice((WHITE, DIM, CYAN)), blink(rnd.uniform(1.5, 4), rnd.uniform(0, 3))))
    # skyline
    x = 8
    while x < W - 8:
        bw, bh = min(rnd.choice((28, 36, 48)), W-8-x), rnd.randrange(30, 90, 6)
        b.append(rect(x, 272-bh, bw, bh, "#1b1b1b"))
        for wy in range(272-bh+8, 262, 12):
            for wx in range(x+6, x+bw-6, 10):
                if rnd.random() < .3:
                    b.append(rect(wx, wy, 4, 4, GOLD, blink(rnd.uniform(3, 9), rnd.uniform(0, 5))))
        x += bw + 4
    name, px = "OMKARNUB", 12
    x0 = (W - text_width(name, px)) / 2
    for i, ch in enumerate(name):
        cx = x0 + i*6*px
        b.append('<g>' + text(ch, cx+6, 62, px, PINK) + text(ch, cx, 56, px, WHITE) +
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0;0 0" '
                 f'keyTimes="0;0.08;0.16;1" dur="4s" begin="{i*.12}s" repeatCount="indefinite"/></g>')
    sub = "> BUILD. BREAK. REBUILD."
    sx = (W - text_width(sub, 3)) / 2
    b.append(f'<clipPath id="t"><rect x="{sx}" y="160" height="24" width="{text_width(sub,3)}">'
             f'<animate attributeName="width" values="0;{text_width(sub,3)};{text_width(sub,3)};0" keyTimes="0;0.4;0.9;1" dur="7s" repeatCount="indefinite"/></rect></clipPath>')
    b.append(f'<g clip-path="url(#t)">{text(sub, sx, 160, 3, CYAN)}</g>')
    for i in range(0, W-16, 24):
        b.append(rect(8+i, 272, 20, 12, PURPLE if i % 48 else LINE))
    svg("header.svg", 292, "".join(b), "OMKARNUB - build, break, rebuild")

def title(name, label, color):
    b = text(label, 40, 19, 3, WHITE) + rect(20, 22, 12, 12, color, blink(1.2))
    for i in range(12):
        b += rect(W-200+i*14, 24, 8, 8, color, blink(1.8, i*.15))
    svg(name, 58, b, label)

def cards():
    # player card
    art = ["....HHHHHH....", "...HHHHHHHH...", "..HHSSSSSSHH..", "..HSSSSSSSSH..", "..SSESSSSESS..",
           "..SSSSSSSSSS..", "...SSSMMSSS...", "....SSSSSS....", "..CCCCSSCCCC..", ".CCCCCCCCCCCC.", ".CCCCPCCPCCCC."]
    col = {"H": "#3a3a3a", "S": "#f0b98d", "E": BG, "M": PINK, "C": PURPLE, "P": CYAN}
    b = [panel(24, 24, 196, 172, CYAN)]
    b.append("<g>" + "".join(rect(52+c*10, 58+r*10, 10, 10, col[k]) for r, row in enumerate(art)
             for c, k in enumerate(row) if k != ".") +
             '<animateTransform attributeName="transform" type="translate" values="0 0;0 -4" calcMode="discrete" dur="1.2s" repeatCount="indefinite"/></g>')
    for i, (k, v, c) in enumerate((("PLAYER", "OMKARNUB", WHITE), ("CLASS", "M.COM STUDENT", CYAN),
                                   ("REALM", "UNIVERSITY OF MUMBAI", GOLD), ("SKILL", "DEVELOPER", PINK))):
        y = 34 + i*44
        b.append(text(k, 250, y, 2, DIM) + text(v, 250, y+18, 3, c))
    svg("player.svg", 220, "".join(b), "M.Com student at University of Mumbai, developer")
    # quests
    b = []
    for i, (n, tag, c, l1, l2) in enumerate((
            ("KANRI", "COMPLETED", CYAN, "OFFLINE UPI EXPENSE TRACKER", "FOR ANDROID. PRIVACY FIRST."),
            ("SOLENNE", "SIDE QUEST", PINK, "CLOCK FACES, A PRESET EDITOR", "AND GLASS WIDGETS."))):
        x = 16 + i*440
        b.append(panel(x, 16, 428, 148, c) + text(n, x+24, 40, 5, WHITE) + text(tag, x+24, 90, 2, c) +
                 text(l1, x+24, 118, 2, DIM) + text(l2, x+24, 138, 2, DIM) + rect(x+392, 40, 12, 12, c, blink(1, i*.5)))
    svg("quests.svg", 180, "".join(b), "Projects: Kanri and Solenne")
    # inventory
    b = []
    items = [("PYTHON", GOLD), ("KOTLIN", PURPLE), ("JAVASCRIPT", GOLD), ("THREE.JS", CYAN), ("VITE", PINK),
             ("HTML", PINK), ("CSS", CYAN), ("ANDROID", CYAN), ("GIT", PINK), ("PYWEBVIEW", PURPLE)]
    for i, (n, c) in enumerate(items):
        x, y = 16 + (i % 5)*175, 16 + (i//5)*66
        b.append(f"<g>{panel(x, y, 168, 56, LINE)}{rect(x+14, y+22, 12, 12, c)}{text(n, x+36, y+21, 2, WHITE)}"
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0;0 0" keyTimes="0;0.06;0.12;1" dur="5s" begin="{i*.2}s" repeatCount="indefinite"/></g>')
    svg("inventory.svg", 148, "".join(b), "Tools: " + ", ".join(n for n, _ in items))

def contributions():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:  # local preview only
        rnd, today = random.Random(7), dt.date.today()
        start = today - dt.timedelta(days=today.isoweekday() % 7 + 25*7)
        return [(start + dt.timedelta(i), 0 if rnd.random() < .3 else int(rnd.random()**2*14))
                for i in range((today-start).days+1)], True
    q = 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 {"Authorization": f"bearer {token}"})
    weeks = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks[-26:] for d in w["contributionDays"]], False

def terrain():
    days, sample = contributions()
    top = max(1, max(n for _, n in days))
    cells = []
    for i, (date, n) in enumerate(days):
        cells.append((i//7, i % 7, math.ceil(n/top*4), 0.12 + (n/top)**.85*4.2))
    weeks, H = cells[-1][0]+1, 440
    levels = ["#222222", "#3d5a14", "#6f9e22", "#b6ff3b", "#ff7a1a"]
    DEG, FR, DUR = math.pi/180, 40, 14
    def ease(t): return max(0, min(1, t))**2*(3-2*max(0, min(1, t)))
    def back(t):
        u = t-1
        return 1 + 2.4*u**3 + 1.4*u*u
    def state(t):  # flat -> rise -> sway -> sink
        rise = ease((t-.08)/.27) if t < .85 else 1-ease((t-.85)/.13)
        yaw = 18*rise + (10*math.sin((t-.35)/.5*2*math.pi) if .35 < t < .85 else 0)
        return rise, yaw*DEG, 56*DEG*rise
    def pose(t):
        rise, yaw, pitch = state(t)
        def raw(x, y, z):
            xr, zr = x*math.cos(yaw)-z*math.sin(yaw), x*math.sin(yaw)+z*math.cos(yaw)
            return xr, zr*math.cos(pitch)-y*math.sin(pitch)
        pts = [raw(x, y, z) for x in (-weeks/2, weeks/2) for z in (-3.5, 3.5) for y in (0, 4.2*rise)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        s = min((W-60)/(max(xs)-min(xs)), (H-130)/(max(ys)-min(ys)))
        cx, cy = W/2-(min(xs)+max(xs))/2*s, (H+56)/2-(min(ys)+max(ys))/2*s
        return rise, lambda x, y, z: f"{cx+raw(x,y,z)[0]*s:.1f},{cy+raw(x,y,z)[1]*s:.1f}"
    frames = [pose(f/FR) for f in range(FR+1)]
    span = math.hypot(weeks, 7)
    a, g = 18*DEG, []
    def shade(c, k): return "#" + "".join(f"{int(int(c[i:i+2], 16)*(1-k)):02x}" for i in (1, 3, 5))
    for col, row, lv, height in sorted(cells, key=lambda c: (c[0]+.5-weeks/2)*math.sin(a) + (c[1]+.5-3.5)*math.cos(a)):
        x0, z0 = col-weeks/2, row-3.5
        x1, z1 = x0+.82, z0+.82
        d = math.hypot(col, row-3)/span
        faces = [[], [], []]
        for rise, p in frames:
            loc = max(0, min(1, rise*1.7 - d*.7))
            h = max(0, height*back(loc))
            faces[0].append(" ".join((p(x0,0,z1), p(x1,0,z1), p(x1,h,z1), p(x0,h,z1))))
            faces[1].append(" ".join((p(x1,0,z0), p(x1,0,z1), p(x1,h,z1), p(x1,h,z0))))
            faces[2].append(" ".join((p(x0,h,z0), p(x1,h,z0), p(x1,h,z1), p(x0,h,z1))))
        for fr, k in zip(faces, (.28, .48, 0)):
            g.append(f'<polygon fill="{shade(levels[lv], k)}" points="{fr[FR//2]}"><animate attributeName="points" '
                     f'dur="{DUR}s" repeatCount="indefinite" values="{";".join(fr)}"/></polygon>')
    total = sum(n for _, n in days)
    head = text("CONTRIBUTION TERRAIN", 28, 24, 3, WHITE)
    head += text(f"{total} CONTRIBUTIONS / {weeks} WEEKS" + (" - SAMPLE DATA" if sample else ""), 28, 54, 2, CYAN)
    head += text("LESS", W-214, H-34, 2, DIM) + "".join(rect(W-158+i*16, H-34, 12, 12, c) for i, c in enumerate(levels))
    head += text("MORE", W-72, H-34, 2, DIM)
    svg("terrain.svg", H, head + "".join(g), f"{total} contributions in the last {weeks} weeks")

OUT.mkdir(exist_ok=True)
header(); cards(); terrain()
title("h-player.svg", "PLAYER CARD", CYAN)
title("h-quests.svg", "QUEST LOG", PINK)
title("h-inventory.svg", "INVENTORY", GOLD)
