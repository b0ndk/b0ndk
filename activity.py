"""Render Bondok's activity card from GitHub's public profile calendar. Python 3.10+."""
from datetime import date
from math import hypot, sin, cos, pi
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


# The board has one cell per day. A pass collects one or two adjacent rows.
# All motion and pickup times come from the same monotonic clock.

LEFT, RIGHT = 64, 856
TILE = 18
TOP = 105
LANES = ((0, 1), (2, 3), (4, 5), (6,))
TURN = 17


def plan(weeks, cells):
    points, pickups, turns = [], {}, []
    step = (RIGHT-LEFT)/(weeks-1)
    clock = 0.0

    def advance(x, y, speed=122):
        nonlocal clock
        if points:
            _, px, py = points[-1]
            clock += hypot(x-px, y-py) / speed
        points.append((clock, x, y))

    for lane, band in enumerate(LANES):
        direction = 1 if lane % 2 == 0 else -1
        base = TOP + TILE * sum(band)/len(band)
        entrance = LEFT-21 if direction > 0 else RIGHT+21
        exit_x = RIGHT+21 if direction > 0 else LEFT-21
        # React to small clusters instead of zigzagging between individual days.
        def bias(c):
            return sum(TOP + TILE*r - base for r in band if (c,r) in cells)

        def centre(c):
            return base + sum(bias(c+k)*w for k,w in
                              [(-2,1),(-1,3),(0,5),(1,3),(2,1)])*.042

        if not points:
            advance(entrance, base)
        first = len(points)-1
        for col in (range(weeks) if direction>0 else reversed(range(weeks))):
            nearby = sum((col+i,r) in cells for i in (-1,0,1) for r in band)
            advance(LEFT+col*step, centre(col), 146 - 5*nearby)
        advance(exit_x, base, 115)
        # Collect when the muzzle, rather than the centre of the body, arrives.
        for col in range(weeks):
            x = LEFT + step*col
            mouth = x - direction*17
            j = first + (col if direction>0 else weeks-1-col) + 1
            while (points[j-1][1]-mouth)*direction > 0:
                j -= 1
            t0,x0,y0 = points[j-1]
            t1,x1,y1 = points[j]
            f = (mouth-x0)/(x1-x0)
            for row in band:
                if (col,row) in cells:
                    pickups[col,row]=(t0+f*(t1-t0),y0+f*(y1-y0)+4)
        # Two sampled quarter ellipses and a short straight create a closed track.
        next_band = LANES[(lane+1)%len(LANES)]
        target = TOP+TILE*sum(next_band)/len(next_band)
        dy = 1 if target>base else -1
        radius = min(TURN,abs(target-base)/2)
        for i in range(1,11):
            a = i*pi/20
            advance(exit_x+direction*TURN*sin(a),base+dy*radius*(1-cos(a)),94)
        mid = clock
        if abs(target-base)>2*radius:
            advance(exit_x+direction*TURN,target-dy*radius,112)
        turns.append(((mid+clock)/2,direction))
        for i in range(1,11):
            a = i*pi/20
            advance(exit_x+direction*TURN*cos(a),target-dy*radius*(1-sin(a)),94)
    assert points[0][1:] == points[-1][1:] and set(pickups) == set(cells)
    return points, pickups, turns


def motion(points, turns):
    duration = points[-1][0]
    def frame(t, value):
        return f'{100*t/duration:.5f}%{{transform:{value}}}'
    path = ''.join(frame(t,f'translate({x:.2f}px,{y:.2f}px)') for t,x,y in points)
    face = frame(0,'scaleX(1)')
    trail = ''
    for t,d in turns:
        # Turn the face in profile at the apex. Keep the body round at all times.
        for dt,k in [(-.22,1),(-.05,.88),(-.002,.77),(.002,-.77),(.05,-.88),(.22,-1)]:
            face += frame(t+dt,f'scaleX({k*d})')
        for dt,opacity in [(-.36,1),(-.17,0),(.17,0),(.35,1)]:
            trail+=f'{100*(t+dt)/duration:.5f}%{{opacity:{opacity}}}'
    face+=frame(duration,'scaleX(1)')
    return """
    text{font-family:'Segoe UI',Arial,sans-serif}
    .runner,.spark{display:none}
    @media (prefers-reduced-motion:no-preference){
      .runner{display:inline;animation:run DURATION linear infinite}
      .face{animation:flip DURATION linear infinite}
      .speed{animation:fade DURATION linear infinite}
      .body{animation:step .28s ease-in-out infinite}
      .foot{animation:paw .28s linear infinite}
      .far{animation-delay:-.14s}
      .ear{animation:flop .28s ease-in-out infinite;transform-origin:3px -10px}
      .muzzle{animation:chew .12s ease-in-out infinite alternate;transform-origin:16px 5px}
      .scarf{animation:flap .39s ease-in-out infinite alternate;transform-origin:-9px 5px}
      .pellet{animation:collect DURATION linear var(--phase) infinite}
      .spark{display:inline;opacity:0;animation:flash DURATION linear var(--phase) infinite}
      @keyframes run{PATH}
      @keyframes flip{FACE}
      @keyframes fade{FADE}
      @keyframes step{0%,100%{transform:translateY(0) rotate(0deg)}25%{transform:translateY(-1.8px) rotate(-3deg)}50%{transform:translateY(0) rotate(1deg)}75%{transform:translateY(-1.3px) rotate(2deg)}}
      @keyframes paw{0%{transform:translate(4px,0)}40%{transform:translate(-4px,0)}65%{transform:translate(-1px,-4px)}85%{transform:translate(3px,-3px)}100%{transform:translate(4px,0)}}
      @keyframes flop{50%{transform:rotate(-10deg) translateY(1px)}}
      @keyframes chew{to{transform:translateY(1px) scaleY(1.32)}}
      @keyframes flap{to{transform:rotate(13deg)}}
      @keyframes collect{
        0%{transform:translateY(0) scale(.16);opacity:0}
        3%{transform:translateY(0) scale(.3);opacity:.1}
        5.8%,99.4%{transform:translateY(0) scale(1);opacity:1}
        99.65%{transform:translateY(0) scale(1.18);opacity:1}
        99.99%{transform:translateY(var(--pull)) scale(.23);opacity:.05}}
      @keyframes flash{
        0%,.16%,1.4%,100%{opacity:0;transform:translateY(0) scale(.25)}
        .49%{opacity:1;transform:translateY(-4px) scale(1)}
        1.38%{opacity:0;transform:translateY(-9px) scale(.32)}}
    }
    """.replace('DURATION',f'{duration:.5f}s').replace('PATH',path).replace('FACE',face).replace('FADE',trail)


PAINT = """
<linearGradient id="fur" x2=".32" y2="1"><stop stop-color="#ffdf91"/><stop offset=".58" stop-color="#ffad51"/><stop offset="1" stop-color="#d56342"/></linearGradient>
<linearGradient id="lens" x2=".5" y2="1"><stop stop-color="#9357eb"/><stop offset=".45" stop-color="#39215d"/><stop offset="1" stop-color="#120f2e"/></linearGradient>
<linearGradient id="tail"><stop stop-color="#846bff" stop-opacity="0"/><stop offset="1" stop-color="#64faff"/></linearGradient>
<radialGradient id="aura"><stop stop-color="#cd8fff" stop-opacity=".78"/><stop offset=".62" stop-color="#8551f9" stop-opacity=".38"/><stop offset="1" stop-color="#673efe" stop-opacity="0"/></radialGradient>
"""

# The paws follow opposing stroke cycles. The scarf lags behind the shoulders.
RUNNER = """
<g class="runner">
 <ellipse rx="34" ry="26" fill="url(#aura)"/>
 <ellipse cx="0" cy="16" rx="21" ry="3.8" fill="#0b0624" opacity=".7"/>
 <g class="face">
  <g class="speed">
   <path d="M-69-4H-12M-55 8H-17M-43-10H-14" fill="none" stroke="url(#tail)" stroke-linecap="round" stroke-width="2.5"/>
   <path d="M-38 2l2-5 1.6 5 4.8 1.5-4.8 1.4-1.6 4.5-2-4.5-4.6-1.4Z" fill="#b3f9ff"/>
  </g>
  <g fill="#ed9651" stroke="#231331" stroke-width="1.8">
   <g class="foot far"><ellipse cx="-11" cy="14" rx="5" ry="3"/><ellipse cx="9" cy="14" rx="4.6" ry="3"/></g>
  </g>
  <g class="body" stroke="#22122e" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">
   <circle cx="-18" cy="5" r="4.3" fill="#fff2d7"/>
   <path d="M-18 6C-19-5-10-10 0-7S13 7 8 12C1 17-18 15-18 6Z" fill="url(#fur)"/>
   <path d="M-12 9Q-5 10-2 3L9 5 8 12Q-5 16-12 9" stroke="none" fill="#fff0d5"/>
   <g class="scarf"><path d="M0 5Q-13 2-21-4L-29-5L-24 0L-30 3Q-20 3-18 5T-2 10Z" fill="#9061ff"/>
    <path d="M-24-2Q-17-2-11 4" fill="none" stroke="#78f3ff" stroke-width="1.5"/></g>
   <path d="M-9 3Q-5 12 9 8L7 12Q-7 15-11 6Z" fill="#6d3cf1"/>
   <circle cx="12.5" cy="-12.4" r="5.6" fill="#ffad6c"/>
   <path d="M-6-6Q-4-13 2-14L0-17Q6-17 10-14Q17-13 19-6L21 0Q25 7 16 10Q2 14-6 8Q-13 3-6-6Z" fill="url(#fur)"/>
   <g class="ear"><circle cx="-5.7" cy="-10.8" r="7.1" fill="#ffc475"/>
    <circle cx="-5.5" cy="-10.5" r="4.2" fill="#c96272" stroke="none"/><path d="M-9-12Q-6-16-3-14" fill="none" stroke="#ffebc6" stroke-width="1.2"/></g>
   <path d="M-6-1Q1-2 6 1L10-2 17 0Q22-2 21 4Q20 10 8 10Q-7 10-6-1Z" fill="#ffe7c0" stroke="none"/>
   <path d="M-7-6L17-7" stroke-width="3"/>
   <path d="M0-7Q7-9 13-7Q13 1 8 1Q1 2 0-7ZM15-7L20-8Q22 0 17 0Q15-1 15-7Z" fill="url(#lens)"/>
   <path d="M3-6L9-6 5-2ZM16-6L19-6 17-3Z" fill="#85f4ff" stroke="none"/>
   <path d="M9-4L7-2" stroke="#e6beff" stroke-width="1.1"/>
   <ellipse cx="3" cy="4.5" rx="3.5" ry="1.7" fill="#ff9688" stroke="none"/>
   <path d="M17 1L22 1Q22 4 19 4Z" fill="#a24559" stroke-width="1"/>
   <g class="muzzle"><path d="M12 4Q16 6 20 4Q19 9 15 8Z" fill="#613149" stroke-width="1.1"/><path d="M16 5h3v1.7h-3Z" fill="#fff" stroke="none"/></g>
  </g>
  <g class="foot" fill="#ffcc8b" stroke="#24122d" stroke-width="1.8">
   <ellipse cx="-10" cy="13.6" rx="5.1" ry="3.3"/><ellipse cx="9" cy="13.4" rx="4.9" ry="3.1"/>
  </g>
 </g>
</g>
"""


def render(rows):
    start, end = rows[0][0], rows[-1][0]
    title = "Bondok’s GitHub contribution calendar"
    print(start, end, title)
    offset = (start.weekday()+1) % 7
    weeks = (len(rows) + offset + 6) // 7
    step = (RIGHT-LEFT)/(weeks-1)
    colors = ["#30274c","#805ce0","#ae83ff","#eb9bff","#77edff"]
    cells, dots, labels = {}, [], []
    for i,(day,count,level) in enumerate(rows):
        col, row = divmod(i + offset, 7)
        x, y = round(LEFT+col*step, 2), TOP+row*TILE
        if row==0 and day.day<=7 and col<=weeks-2:
            labels.append(text(x-5,78,day.strftime("%b"),16,"#bcaee2",500))
        dots.append(f'<rect x="{x-6.3:.2f}" y="{y-6.3:.1f}" width="12.6" height="12.6" rx="4" fill="#2c2347"/>')
        if count:
            cells[col,row] = level
    points, pickups, turns = plan(weeks,cells)
    style = motion(points,turns)
    duration = points[-1][0]
    player = RUNNER if cells else ""
    for (col,row),level in cells.items():
        x,y = LEFT+col*step, TOP+row*TILE
        at, muzzle = pickups[col,row]
        # Start every pellet on the same lap, including on initial paint.
        phase = at-duration
        dots.append(f'<g transform="translate({x:.2f} {y})" style="--phase:{phase:.5f}s;--pull:{muzzle-y:.2f}px">')
        dots.append(f'<circle r="{3.45+level*.58:.2f}" fill="{colors[level]}" class="pellet"/>')
        if level>=3:
            dots.append('<path class="spark" fill="#fff2b7" d="M0-8L1.5-2 6 0 1.5 2 0 8-1.5 2-6 0-1.5-2Z"/>')
        dots.append('</g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 274" width="920" height="274" role="img">
    <title>{title}</title><defs>{PAINT}<style>{style}</style>
    <linearGradient id="bg" x2="1" y2=".6"><stop stop-color="#291a4d"/><stop offset=".52" stop-color="#19132f"/><stop offset="1" stop-color="#120f25"/></linearGradient>
    <linearGradient id="edge"><stop stop-color="#c29aff"/><stop offset=".55" stop-color="#6848a0"/><stop offset="1" stop-color="#4bbacf"/></linearGradient>
    <clipPath id="board"><rect x="5" y="81" width="910" height="155" rx="10"/></clipPath></defs>
    <rect x="1" y="1" width="918" height="272" rx="23" fill="url(#bg)" stroke="url(#edge)" stroke-width="2"/>
    <path d="M39 41h9l5-16 7 24 6-14 4 6h9" fill="none" stroke="#ae91ff" stroke-linecap="round" stroke-linejoin="round" stroke-width="3.5"/>'''
    svg += text(93,46,"GitHub activity",26,"#eeeaff",700)
    svg += text(877,45,start.strftime("%d %b %Y")+" – "+end.strftime("%d %b %Y"),20,"#b7a7db",500,"end")
    svg += "".join(labels)+'<g clip-path="url(#board)">'+"".join(dots)+player+'</g>'
    svg += text(39,254,"@b0ndk",17,"#beaadf")+text(674,254,"Less",16,"#b6a6d0",500)
    for i,c in enumerate(colors):
        svg+=f'<rect x="{721+i*20}" y="241" width="13" height="13" rx="4" fill="{c}"/>'
    svg += text(828,254,"More",16,"#b6a6d0",500)+'</svg>'
    ET.fromstring(svg)
    return svg


if __name__ == "__main__":
    Path("activity.svg").write_text(render(calendar()), encoding="utf-8")
