"""Replay the real public GitHub contribution calendar as an animated spider hunt.

The spider follows adjacent grid positions; active cells fade when reached.
A color strip records each captured active day. No fabricated contribution data.
Only the generated SVG is rewritten, atomically, after the public data validates.
"""
from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
import os
import re
from urllib.parse import quote
from generate_stats import CalendarParser, parse_calendar, get

OUT = Path(__file__).resolve().parents[1] / "assets" / "v3-spider-network.svg"
COLORS = ["#172642", "#3d5890", "#8e324f", "#c82a45", "#f54c60"]
DURATION = 52.0
START = 0.015
END = 0.955


def route_for(weeks):
    """Orthogonal, continuous, alternating column sweep; one visit per position."""
    return [(col, row) for col in range(weeks)
            for row in (range(7) if col % 2 == 0 else range(6, -1, -1))]


def fmt(t):
    return f"{t:.8f}"


def timing(step, total):
    return START + (END - START) * step / max(1, total - 1)


def render(html, today):
    stats = parse_calendar(html, today)
    parser = CalendarParser()
    parser.feed(html)
    days = sorted(parser.cells)
    start = days[0] - timedelta(days=(days[0].weekday()+1) % 7)
    weeks = (days[-1]-start).days // 7 + 1
    # Layout capped at 54 weeks; all cells remain inside the SVG.
    step = min(17, 911 / weeks)
    x0, y0 = 48, 94
    size = step - 3.5
    grid = {}
    for d in days:
        col, row = divmod((d-start).days, 7)
        cell, level, direct = parser.cells[d]
        if level not in ("0", "1", "2", "3", "4"):
            raise ValueError("Unexpected calendar level; existing SVG retained")
        n = int(level)
        tip = parser.tips.get(cell, "") or f"{d.isoformat()} — contribution level {n}"
        grid[col, row] = (d, n, tip)

    route = route_for(weeks)
    indices = {pos: i for i, pos in enumerate(route)}
    active = [pos for pos in route if pos in grid and grid[pos][1] > 0]
    total = len(route)
    dur = f"{DURATION:g}s"
    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="319" viewBox="0 0 1000 319" role="img" aria-label="Spider Network: replay of actual public GitHub contributions. Spider collects each active day and builds a colored strip.">',
         '<title>Spider Network — contribution replay</title>',
         '<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#172b4e"/><stop offset="1" stop-color="#081225"/></linearGradient></defs>',
         '<style>.static{display:none}@media(prefers-reduced-motion:reduce){.replay{display:none}.static{display:inline}}</style>',
         '<rect x="1" y="1" width="998" height="317" rx="14" fill="url(#bg)" stroke="#395782"/>']

    def text(x, y, value, size=14, fill="#a7bad9", weight=400, anchor="start"):
        p.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>')

    text(31, 39, "Spider Network", 27, "#f5f1e7", 800)
    text(969, 39, f"{stats['contributions']:,} contributions · rolling year", 15, "#ff6e80", 700, "end")
    last_label_x = -100
    for d in days:
        col, _ = divmod((d-start).days, 7)
        x = x0 + col*step
        # Skip a partial first month when the next month label would overlap.
        next_month = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        if d == days[0] and d.day != 1 and (next_month-d).days < 14:
            continue
        if (d.day == 1 or d == days[0]) and x-last_label_x >= 30:
            text(x, 79, d.strftime("%b"), 11)
            last_label_x = x

    def box(pos, animated):
        col, row = pos
        d, n, tip = grid[pos]
        x, y = x0 + col*step, y0 + row*step
        color = COLORS[n]
        p.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{size:.3f}" height="{size:.3f}" rx="2.6" fill="{color}"><title>{escape(tip)}</title>')
        if animated and n:
            hit = timing(indices[pos], total)
            fade_end = hit + 0.003
            p.append(f'<animate attributeName="fill" values="{color};{color};{COLORS[0]};{COLORS[0]}" keyTimes="0;{fmt(hit)};{fmt(fade_end)};1" dur="{dur}" repeatCount="indefinite"/>')
        p.append('</rect>')

    # Complete original calendar for reduced-motion; animated version starts identical.
    p.append('<g class="static">')
    for pos in grid:
        box(pos, False)
    p.append('</g><g class="replay">')
    for pos in grid:
        box(pos, True)
    p.append('</g>')

    def center(pos):
        return (x0 + pos[0]*step + size/2, y0 + pos[1]*step + size/2)

    coords = [center(pos) for pos in route]
    ox, oy = coords[0]
    path = "M " + " L ".join(f"{x-ox:.4f} {y-oy:.4f}" for x, y in coords)
    # Three trailing silk beads (same path/timing but delayed by one grid step).
    dt = (END-START) / max(1, total-1)
    p.append(f'<g class="replay" transform="translate({ox:.4f} {oy:.4f})">')
    for i in (3, 2, 1):
        delta = dt*i
        p.append(f'<g opacity="0"><circle r="{2.2+i*.3:.1f}" fill="#f7e8df" fill-opacity="{.65-i*.1:.2f}"/>'
                 f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{fmt(START+delta)};{fmt(START+delta+.001)};{fmt(END+delta)};{fmt(END+delta+.008)};1" dur="{dur}" repeatCount="indefinite"/>'
                 f'<animateMotion path="{path}" keyPoints="0;0;1;1" keyTimes="0;{fmt(START+delta)};{fmt(END+delta)};1" calcMode="linear" dur="{dur}" repeatCount="indefinite"/></g>')
    # Spider is vertically oriented in its own coordinate frame, and rotates onto the path.
    spider = '''<g transform="rotate(90) scale(.70)" stroke="#f6ede9" stroke-width="1.65" stroke-linecap="round" fill="none">
    <ellipse cy="2" rx="6" ry="7.3" fill="#d92d45"/><circle cy="-6" r="3.7" fill="#d92d45"/>
    <path d="M-4 -3 -10 -10 -14 -10 M4 -3 10 -10 14 -10 M-5 0 -12 -2 -15 1 M5 0 12 -2 15 1 M-5 4 -12 7 -14 11 M5 4 12 7 14 11 M-3 7 -7 12 -8 15 M3 7 7 12 8 15"/>
    <path d="M-1 -7h.1M1 -7h.1" stroke="#fff" stroke-width="1.9"/>
    </g>'''
    p.append(f'<g>{spider}<animateMotion path="{path}" rotate="auto" keyPoints="0;0;1;1" keyTimes="0;{START};{END};1" calcMode="linear" dur="{dur}" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{END};.98;.995;1" dur="{dur}" repeatCount="indefinite"/></g></g>')

    # Collected days appear on the lower strip in the order visited by the spider.
    p.append('<path d="M31 222H969" stroke="#34517c"/>')
    text(31, 243, "Collected activity", 13, "#f5f1e7", 700)
    text(969, 243, f"{len(active)} active days · replay", 12, "#ff8290", 600, "end")
    p.append('<rect x="31" y="252" width="938" height="12" rx="4" fill="#132039" stroke="#304c77"/>')
    if active:
        segment_width = 938 / len(active)
        for klass, animated in (("static", False), ("replay", True)):
            p.append(f'<g class="{klass}">')
            for j, pos in enumerate(active):
                n = grid[pos][1]
                x = 31+j*segment_width
                opacity = ' opacity="0"' if animated else ""
                p.append(f'<rect x="{x:.4f}" y="252" width="{segment_width:.4f}" height="12" fill="{COLORS[n]}"{opacity}>')
                if animated:
                    hit = timing(indices[pos], total)
                    p.append(f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{fmt(hit)};{fmt(hit+.003)};1" dur="{dur}" repeatCount="indefinite"/>')
                p.append('</rect>')
            p.append('</g>')
    text(31, 296, "Public GitHub calendar · each captured segment represents one active day", 11)
    text(766, 296, "Less", 11)
    for i, color in enumerate(COLORS):
        p.append(f'<rect x="{800+i*24}" y="283" width="17" height="14" rx="2" fill="{color}"/>')
    text(969, 296, "More", 11, anchor="end")
    p.append('</svg>')
    return "\n".join(p)+"\n"


def main():
    login = os.environ.get("GITHUB_USERNAME", "icebear740")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", login):
        raise ValueError("Invalid username")
    html = get(f"https://github.com/users/{quote(login, safe='')}/contributions")
    svg = render(html, datetime.now(timezone.utc).date())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temp = OUT.with_suffix(".svg.tmp")
    temp.write_text(svg, encoding="utf-8")
    temp.replace(OUT)
    print("Spider Network contribution replay generated from the public GitHub calendar.")


if __name__ == "__main__":
    main()
