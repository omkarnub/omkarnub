#!/usr/bin/env python3
"""Draws the profile's pixel-art SVGs. No dependencies.
Heatmap idea after KokonutUI's Activity Terrain (MIT, @dorianbaffier)."""
import datetime as dt, json, math, os, random, re, urllib.request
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

# accent pairs the profile cycles through (visitors land on a moving palette)
THEMES = [(CYAN, PINK), ("#22e5ff", "#ff3d81"), ("#ffb000", "#ff4d3d"), ("#3dffa2", "#4d9fff"), ("#e8e8e8", "#ff2d2d")]

def scale(c, m): return "#" + "".join(f"{int(int(c[i:i+2], 16)*m):02x}" for i in (1, 3, 5))

def colorize(body):
    lookup = {}
    for which, base in enumerate((CYAN, PINK)):
        for level in (1, .62, .35):
            for k in (0, .28, .48):
                lookup.setdefault(scale(scale(base, level), 1-k), (which, level, k))
    used = {}
    def swap(m):
        c = m.group(1)
        if c not in lookup: return m.group(0)
        used[c] = lookup[c]
        return f'class="c{c[1:]}" {m.group(0)}'
    body = re.sub(r'fill="(#[0-9a-f]{6})"', swap, body)
    css, n = "", len(THEMES)
    for c, (which, level, k) in used.items():
        stops = "".join(f"{i*100/n:.0f}%,{(i+.75)*100/n:.0f}%{{fill:{scale(scale(t[which], level), 1-k)}}}" for i, t in enumerate(THEMES))
        stops += f"100%{{fill:{c}}}"
        css += f"@keyframes k{c[1:]}{{{stops}}}.c{c[1:]}{{animation:k{c[1:]} {n*5}s linear infinite}}"
    return f"<style>{css}</style>{body}"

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
        f'shape-rendering="crispEdges" role="img" aria-label="{label}">{colorize(panel(0,0,W,h,LINE,BG)+body)}</svg>')

def sprite(rows, x, y, px, colors, extra=""):
    return "<g>" + "".join(rect(x+c*px, y+r*px, px, px, colors[k]) for r, row in enumerate(rows)
                           for c, k in enumerate(row) if k in colors) + extra + "</g>"

def bob(dy, dur): return f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {dy};0 0" dur="{dur}s" repeatCount="indefinite"/>'

MOON = ["..####..", ".####...", "####....", "###.....", "###.....", "####....", ".####..#", "..####.."]
SAT = ["aa.....aa", "aa..#..aa", "aaa###aaa", "aa..#..aa", "aa.....aa"]
CHIP = [".#.#.#.", "#######", ".#aaa#.", "##aaa##", ".#aaa#.", "#######", ".#.#.#."]
CODE = ["..#...a...#..", ".#....a....#.", "#....a......#", ".#...a.....#.", "..#.a.....#.."]
CUBE = ["...##...", ".##aa##.", "#aaaaaa#", "##aaaa##", "#.####.#", "#..##..#", ".#.##.#.", "...##..."]
USERI = ["..###..", ".#####.", "..###..", ".......", ".#####.", "#######", "#######"]
TERM = ["########", "#......#", "#a.....#", "#.a....#", "#a..aa.#", "#......#", "########"]
GRAPH = [".......a", ".....a.a", ".....a.a", "...#.a.a", "...#.a.a", ".#.#.a.a", ".#.#.a.a"]
WALLET = ["#########.", "#.......#.", "##########", "#........#", "#.....aaa#", "#.....a.a#", "#.....aaa#", "##########"]
CLOCK = ["...####...", ".##....##.", ".#..a...#.", "#...a....#", "#...aaa..#", "#........#", ".#......#.", ".##....##.", "...####..."]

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
    b.append(sprite(MOON, 790, 26, 6, {"#": "#d9d9d2"}))
    b.append(sprite(SAT, 60, 40, 5, {"#": WHITE, "a": CYAN}, bob(8, 4)))
    b.append(sprite(CHIP, 66, 118, 5, {"#": DIM, "a": PINK}, bob(-7, 3.5)))
    b.append(sprite(CODE, 786, 112, 5, {"#": WHITE, "a": CYAN}, bob(7, 4.5)))
    for i, (sx0, sy) in enumerate(((140, 20), (560, 14), (330, 120))):
        trail = "".join(rect(sx0-j*7, sy-j*4, 4, 4, (WHITE, CYAN, CYAN, DIM, LINE)[j]) for j in range(5))
        b.append(f'<g opacity="0">{trail}<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.04;0.12;1" dur="7s" begin="{i*2.3}s" repeatCount="indefinite"/>'
                 f'<animateTransform attributeName="transform" type="translate" values="0 0;140 80;140 80" keyTimes="0;0.12;1" dur="7s" begin="{i*2.3}s" repeatCount="indefinite"/></g>')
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

def title(name, label, icon):
    b = sprite(icon, 20, 15, 4, {"#": CYAN, "a": PINK}) + text(label, 66, 19, 3, WHITE)
    x = 66 + text_width(label, 3) + 18
    b += rect(x, 28, W-x-118, 2, LINE) + rect(x, 27, 24, 4, CYAN, f'<animate attributeName="x" values="{x};{W-142};{x}" dur="6s" repeatCount="indefinite"/>')
    for i in range(6):
        b += rect(W-102+i*14, 25, 8, 8, PINK if i % 2 else CYAN, blink(2.4, i*.2))
    svg(name, 58, b, label)

def cards():
    # profile card
    P = 7
    def r(x, y, w, h, c, extra=""): return rect(36+x*P, 27+y*P, w*P, h*P, c, extra)
    skin, shade_, hair, hi, frame, lens = "#d9a074", "#b57d55", "#17120f", "#3a2c23", "#030303", "#b9d7e2"
    b = [panel(24, 20, 196, 184, CYAN), rect(32, 28, 180, 168, "#1d1d1d")]
    b += [rect(32, y, 180, 2, "#242424") for y in range(36, 196, 12)]
    b += [r(*q) for q in (
        # hoodie
        (3,20,18,4,"#2b2b2b"), (5,19,14,1,"#2b2b2b"), (7,18,3,3,"#3d3d3d"), (14,18,3,3,"#3d3d3d"),
        (9,21,1,3,CYAN), (14,21,1,3,CYAN),
        # neck, ears, face
        (10,16,4,4,shade_), (5,9,1,3,shade_), (18,9,1,3,shade_), (6,5,12,11,skin), (7,16,10,1,skin),
        (9,17,6,1,skin), (16,6,2,10,shade_),
        # hair
        (7,1,11,1,hair), (6,2,13,1,hair), (5,3,14,3,hair), (5,6,2,3,hair), (17,6,2,3,hair),
        (7,6,4,1,hair), (9,2,6,1,hi), (8,3,3,1,hi),
        # brows, nose, mouth
        (7,8,4,1,hair), (13,8,4,1,hair), (11,11,1,2,shade_), (11,13,2,1,shade_), (10,15,4,1,"#7a3f34"), (14,14,1,1,"#7a3f34"))]
    for x in (79, 125):
        b.append(rect(x+4, 93, 30, 22, "#b9d7e2").replace('/>', '/>').replace('<rect ', '<rect opacity="0.22" '))
        b.append(rect(x+12, 100, 14, 8, "#f4f4f0") + rect(x+16, 100, 7, 8, "#24160f"))
        b += [rect(x, 89, 36, 5, frame), rect(x, 113, 36, 4, frame), rect(x, 89, 4, 28, frame), rect(x+32, 89, 4, 28, frame)]
        b.append(rect(x+6, 96, 4, 4, "#ffffff", '<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.08;0.16;1" dur="4s" repeatCount="indefinite"/>'))
    b += [rect(115, 95, 10, 5, frame), rect(71, 95, 8, 5, frame), rect(161, 95, 8, 5, frame)]
    b.append(rect(32, 28, 180, 3, CYAN, '<animate attributeName="y" values="28;192;28" dur="5s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.5;0.5" dur="5s" repeatCount="indefinite"/>'))
    for i, (k, v, c) in enumerate((("NAME", "OMKARNUB", WHITE), ("DEGREE", "B.TECH STUDENT", CYAN),
                                   ("UNIVERSITY", "MUMBAI", GOLD), ("ROLE", "DEVELOPER", PINK))):
        y = 30 + i*46
        b.append(text(k, 250, y, 2, DIM) + text(v, 250, y+18, 3, c))
    b.append(panel(624, 24, 252, 172, LINE) + text("BUILDS", 644, 42, 2, DIM))
    for i, (t, c) in enumerate((("ANDROID APPS", CYAN), ("DESKTOP APPS", PINK), ("3D WEB", CYAN))):
        y = 76 + i*38
        b.append(rect(644, y+2, 10, 10, c, blink(2.4, i*.4)) + text(t, 666, y, 2, WHITE) + rect(666, y+20, 180, 2, LINE) +
                 rect(666, y+20, 24, 2, c, f'<animate attributeName="x" values="666;822;666" dur="{4+i}s" repeatCount="indefinite"/>'))
    svg("player.svg", 224, "".join(b), "B.Tech student at University of Mumbai, developer")
    # quests
    b = []
    for i, (n, tag, c, l1, l2) in enumerate((
            ("KANRI", "COMPLETED", CYAN, "OFFLINE UPI EXPENSE TRACKER", "FOR ANDROID. PRIVACY FIRST."),
            ("SOLENNE", "COMPLETED", PINK, "CLOCK FACES, A PRESET EDITOR", "AND GLASS WIDGETS."))):
        x = 16 + i*440
        b.append(panel(x, 16, 428, 148, c) + text(n, x+24, 40, 5, WHITE) + text(tag, x+24, 90, 2, c) +
                 text(l1, x+24, 118, 2, DIM) + text(l2, x+24, 138, 2, DIM) + sprite(CLOCK if i else WALLET, x+350, 36, 6, {"#": c, "a": WHITE}, bob(-5, 3+i)))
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

def footer():
    rnd, b = random.Random(9), []
    for i in range(56):
        h, h2 = rnd.randrange(8, 44, 4), rnd.randrange(8, 44, 4)
        d = f"{rnd.uniform(1, 2.4):.1f}s"
        b.append(f'<rect x="{520+i*6}" y="{100-h}" width="4" height="{h}" fill="{CYAN if i % 7 else PINK}">'
                 f'<animate attributeName="height" values="{h};{h2};{h}" dur="{d}" repeatCount="indefinite"/>'
                 f'<animate attributeName="y" values="{100-h};{100-h2};{100-h}" dur="{d}" repeatCount="indefinite"/></rect>')
    # laptop, mug, desk
    b.append(rect(44, 34, 120, 70, DIM) + rect(50, 40, 108, 58, "#111111") + rect(28, 104, 152, 8, DIM) + rect(8, 112, W-16, 6, LINE))
    for i, w in enumerate((60, 84, 44, 72)):
        b.append(rect(58+(i % 2)*10, 48+i*12, w, 4, CYAN if i % 2 else PINK,
                      f'<animate attributeName="width" values="0;{w};{w}" keyTimes="0;0.5;1" dur="3s" begin="{i*.4}s" repeatCount="indefinite"/>'))
    b.append(rect(206, 80, 34, 32, WHITE) + rect(240, 86, 10, 6, WHITE) + rect(246, 92, 6, 8, WHITE) + rect(240, 98, 10, 6, WHITE))
    for i in range(3):
        b.append(rect(212+i*10, 66, 4, 10, DIM, blink(1.6, i*.4)))
    b.append(text("THANKS FOR VISITING", 275, 66, 2, WHITE) + text("> EOF_", 275, 90, 2, CYAN))
    svg("footer.svg", 130, "".join(b), "Thanks for visiting")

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
    levels = ["#222222", scale(CYAN, .35), scale(CYAN, .62), CYAN, PINK]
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
    def shade(c, k): return scale(c, 1-k)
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
header(); cards(); terrain(); footer()
title("h-player.svg", "PROFILE", USERI)
title("h-quests.svg", "PROJECTS", TERM)
title("h-inventory.svg", "STACK", CHIP)
title("h-terrain.svg", "ACTIVITY", GRAPH)
