"""Render Bondok's activity card from GitHub's public profile calendar. Python 3.10+."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import re
import xml.etree.ElementTree as ET


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days, self.labels, self.current = {}, {}, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a and "data-level" in a:
            self.days[date.fromisoformat(a["data-date"])] = (int(a["data-level"]), a["id"], a.get("aria-labelledby"))
        if tag == "tool-tip":
            self.current = [a.get("for"), a.get("id")]

    def handle_data(self, data):
        if self.current and data.strip():
            for key in self.current:
                if key:
                    self.labels[key] = self.labels.get(key, "") + data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.current = None

    def results(self):
        rows = []
        for day, (level, key, tooltip) in sorted(self.days.items()):
            label = self.labels.get(key) or self.labels.get(tooltip, "")
            match = re.search(r"(\d[\d,]*|No)\s+contributions?\b", label, re.I)
            if not match:
                raise ValueError(f"Missing contribution label on {day}")
            count = 0 if match[1].lower() == "no" else int(match[1].replace(",", ""))
            if level not in range(5) or bool(count) != bool(level):
                raise ValueError(f"Inconsistent level on {day}")
            rows.append((day, count, level))
        if not 360 <= len(rows) <= 372 or (rows[-1][0] - rows[0][0]).days != len(rows)-1:
            raise ValueError("Incomplete calendar. Keeping the last successful card.")
        return rows


def calendar():
    url = "https://github.com/users/b0ndk/contributions"
    req = Request(url, headers={"User-Agent":"b0ndk-profile-card", "Accept-Language":"en-US"})
    with urlopen(req, timeout=35) as response:
        parser = Calendar()
        parser.feed(response.read().decode("utf-8"))
    return parser.results()


def text(x, y, label, size, color="#efeaff", weight=600, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{label}</text>'


def render(rows):
    total = sum(n for d,n,level in rows)
    active = sum(n > 0 for d,n,level in rows)
    best = run = 0
    for day, n, level in rows:
        run = run + 1 if n else 0
        best = max(run, best)
    start, end = rows[0][0], rows[-1][0]
    title = f"{total:,} contributions · {active} active days · {best} day best streak"
    print(start, end, title)
    offset = (start.weekday()+1) % 7
    weeks = (len(rows) + offset + 6) // 7
    step = 832 / (weeks-1)
    colors = ["#32294f","#7555ca","#a17bff","#e49bff","#75ebff"]
    route, dots, labels = [], [], []
    for i,(day, count, level) in enumerate(rows):
        col, row = divmod(i + offset, 7)
        x, y = round(44 + col*step, 2), 212 + 16*row
        if row==0 and day.day<=7 and col<=weeks-3:
            labels.append(text(x-5,192,day.strftime("%b"),16,"#b4a4d9",500))
        dots.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="3.5" fill="#292140"/>')
        if count:
            route.append((col, row if col%2==0 else 6-row, x, y, level))
    route.sort()
    travel = [0.0]
    for a,b in zip(route, route[1:]):
        travel.append(travel[-1]+((b[2]-a[2])**2+(b[3]-a[3])**2)**.5)
    seconds = max(18,travel[-1]/180)
    keys, player = [], ""
    for (_,_,x,y,level),distance in zip(route,travel):
        at = .65 + distance/180
        keys.append(f"{100*at/(seconds+3.8):.4f}%{{transform:translate({x}px,{y}px)}}")
        dots.append(f'<circle cx="{x}" cy="{y}" r="{3.1+level*.64:.2f}" fill="{colors[level]}" class="pellet" style="animation-delay:{at:.3f}s"/>')
    if route:
        keys.insert(0, "0%{transform:translate(5px,212px)}")
        keys.append("100%{transform:translate(953px,260px)}")
        player = '''<g class="runner"><g class="bounce">
        <ellipse rx="17" ry="16" fill="#8951ef" opacity=".28"/>
        <g fill="#ffac64" stroke="#21112f" stroke-width="1.8"><circle cx="-8" cy="-8" r="5"/><circle cx="8" cy="-8" r="5"/>
        <path d="M-11-4 Q0-16 11-4 C20 15-19 15-11-4Z"/></g>
        <ellipse cy="4" rx="10" ry="5.4" fill="#ffefcc"/>
        <path d="M-11-4H11 Q10 3 3 1L0-2 -3 1Q-10 3-11-4Z" fill="#211633"/>
        <path d="M-6-3L-8-1M5-3L3-1" stroke="#88efff" stroke-width="1.6"/>
        <ellipse cy="3" rx="2.1" ry="1.4" fill="#d26568"/>
        <circle cy="6" r="1.6" fill="#793740"/></g></g>'''
    duration = seconds + 3.8
    style = """
    text{font-family:'Segoe UI',Arial,sans-serif}
    .runner{display:none}
    @media (prefers-reduced-motion:no-preference){
    .runner{display:inline;animation:walk TIME linear infinite}
    .pellet{animation:nibble TIME linear infinite}
    .bounce{animation:bob .23s ease-in-out alternate infinite}
    @keyframes bob{to{transform:translateY(-2px) rotate(5deg)}}
    @keyframes walk{KEYS}
    @keyframes nibble{0%,5%{opacity:.08}8%,99.7%{opacity:1}100%{opacity:.08}}
    }
    """.replace("TIME",f"{duration:.4f}s").replace("KEYS","".join(keys))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 368" width="920" height="368" role="img">
    <title>{title}</title><defs><style>{style}</style>
    <linearGradient id="bg" x2="1" y2=".6"><stop stop-color="#291a4d"/><stop offset=".52" stop-color="#19132f"/><stop offset="1" stop-color="#120f25"/></linearGradient>
    <linearGradient id="edge"><stop stop-color="#c29aff"/><stop offset=".55" stop-color="#6848a0"/><stop offset="1" stop-color="#4bbacf"/></linearGradient>
    <clipPath id="board"><rect x="29" y="198" width="862" height="127" rx="10"/></clipPath></defs>
    <rect x="1" y="1" width="918" height="366" rx="23" fill="url(#bg)" stroke="url(#edge)" stroke-width="2"/>
    <path d="M39 41h9l5-16 7 24 6-14 4 6h9" fill="none" stroke="#ae91ff" stroke-linecap="round" stroke-linejoin="round" stroke-width="3.5"/>'''
    svg += text(93,46,"GitHub activity",26,"#eeeaff",700)
    svg += text(877,45,start.strftime("%d %b %Y")+" – "+end.strftime("%d %b %Y"),20,"#b7a7db",500,"end")
    svg += '<path d="M324 74v75M599 74v75" stroke="#4e3a70" stroke-width="2"/>'
    for x,n,label,c in [(180,total,"Contributions","#c2a3ff"),(461,active,"Active days","#79e5ff"),(739,best,"Best streak","#ffabda")]:
        svg += text(x,114,f"{n:,}",52,c,700,"middle")+text(x,149,label,24,"#e0d8f8",500,"middle")
    svg += "".join(labels)+'<g clip-path="url(#board)">'+"".join(dots)+player+'</g>'
    svg += text(39,348,"@b0ndk",17,"#beaadf")+text(674,348,"Less",16,"#b6a6d0",500)
    for i,c in enumerate(colors):
        svg+=f'<rect x="{721+i*20}" y="335" width="13" height="13" rx="4" fill="{c}"/>'
    svg += text(828,348,"More",16,"#b6a6d0",500)+'</svg>'
    ET.fromstring(svg)
    return svg


if __name__ == "__main__":
    Path("activity.svg").write_text(render(calendar()), encoding="utf-8")
