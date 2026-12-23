"""Render the actual public GitHub contribution calendar as a themed SVG."""
from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
import os, re
from urllib.parse import quote
from generate_stats import CalendarParser, parse_calendar, get

OUT = Path(__file__).resolve().parents[1] / "assets" / "v3-spider-network.svg"

def render(html, today):
    stats = parse_calendar(html, today)  # strict validation from existing V2 generator
    parser = CalendarParser()
    parser.feed(html)
    days = sorted(parser.cells)
    start = days[0] - timedelta(days=(days[0].weekday()+1)%7)
    colors = ["#172642","#3d5890","#8e324f","#c82a45","#f54c60"]
    x0,y0,step = 48,104,17
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="293" viewBox="0 0 1000 293" role="img" aria-label="Animated spider traverses the public GitHub contribution calendar">',
             '<title>Spider Network — public contributions</title>',
             '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#172b4e"/><stop offset="1" stop-color="#081225"/></linearGradient></defs>',
             '<style>.static-spider{display:none}@media(prefers-reduced-motion:reduce){.moving-spider{display:none}.static-spider{display:inline}}</style>',
             '<rect x="1" y="1" width="998" height="291" rx="14" fill="url(#bg)" stroke="#395782"/>']
    def text(x,y,value,size=14,fill="#a7bad9",weight=400,anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(value)}</text>')
    text(31,40,"Spider Network",28,"#f5f1e7",800)
    text(969,40,f"{stats['contributions']:,} contributions · rolling year",16,"#ff6e80",700,"end")
    labels=set()
    points={}
    for d in days:
        delta=(d-start).days; week,row=divmod(delta,7); x=x0+week*step; y=y0+row*step
        cell, level, direct=parser.cells[d]
        if level not in ("0","1","2","3","4"):
            raise ValueError("Unexpected calendar level; old image retained")
        n=int(level); tip=parser.tips.get(cell,"") or f"{d.isoformat()} — contribution level {n}"
        if d.day==1 or d==days[0]:
            if d.month not in labels:
                labels.add(d.month)
                text(x,89,d.strftime("%b"),11)
        parts.append(f'<rect x="{x}" y="{y}" width="13.5" height="13.5" rx="2.5" fill="{colors[n]}"><title>{escape(tip)}</title></rect>')
        points.setdefault(row,[]).append((x+6.75,y+6.75))
    # Traverse each row in alternating directions, visiting every actual calendar cell.
    route=[]
    for row in sorted(points):
        route.extend(sorted(points[row], reverse=bool(row%2)))
    first=route[0]
    path="M "+" L ".join(f"{x-first[0]:.2f} {y-first[1]:.2f}" for x,y in route)
    spider='''<g stroke="#f9eee8" stroke-width="1.5" stroke-linecap="round" fill="none">
    <ellipse cy="2" rx="5.5" ry="7" fill="#d92d45"/><circle cy="-6" r="3.5" fill="#d92d45"/>
    <path d="M-4 -3 -10 -10 -14 -10 M4 -3 10 -10 14 -10 M-5 0 -12 -2 -15 1 M5 0 12 -2 15 1 M-5 4 -12 7 -14 11 M5 4 12 7 14 11 M-3 7 -7 12 -8 15 M3 7 7 12 8 15"/>
    </g>'''
    parts.append(f'<g transform="translate({first[0]} {first[1]})"><g class="moving-spider">{spider}<animateMotion path="{path}" dur="45s" repeatCount="indefinite" calcMode="paced"/></g><g class="static-spider">{spider}</g></g>')
    parts.append('<path d="M31 242H969" stroke="#34517c"/>')
    text(31,271,"Public GitHub calendar · anonymous private activity when enabled",12)
    text(766,271,"Less",11)
    for i,c in enumerate(colors):
        parts.append(f'<rect x="{800+i*24}" y="258" width="17" height="14" rx="2" fill="{c}"/>')
    text(969,271,"More",11,anchor="end")
    parts.append("</svg>")
    return "\n".join(parts)+"\n"

def main():
    login=os.environ.get("GITHUB_USERNAME","icebear740")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}",login):
        raise ValueError("Invalid username")
    html=get(f"https://github.com/users/{quote(login,safe='')}/contributions")
    svg=render(html,datetime.now(timezone.utc).date())
    # No stale image replacement on error; only write after validation.
    OUT.parent.mkdir(parents=True,exist_ok=True)
    temp=OUT.with_suffix(".svg.tmp")
    temp.write_text(svg,encoding="utf-8")
    temp.replace(OUT)
    print("Spider Network generated from public GitHub calendar.")
if __name__=="__main__":
    main()
