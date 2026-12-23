"""Generate local, theme-aware SVGs from public GitHub data. No external packages."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

def get(url, *, api=False):
    headers = {"User-Agent": "REIVAL-Public-Profile-Stats/2.0", "Accept-Language": "en-US,en;q=0.9"}
    if api:
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
    else:
        headers["Accept"] = "text/html"
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            return response.read().decode("utf-8")
    except HTTPError as exc:
        # A repository-scoped installation token may not authorize other repos.
        # Retry public REST endpoints once without credentials, never private data.
        if api and "Authorization" in headers and exc.code in (403, 404):
            headers.pop("Authorization")
            with urlopen(Request(url, headers=headers), timeout=30) as response:
                return response.read().decode("utf-8")
        raise RuntimeError(f"GitHub returned HTTP {exc.code}; existing SVGs preserved") from None

class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells, self.tips, self.text = {}, {}, []
        self.tip_id = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and a.get("data-date") and "ContributionCalendar-day" in a.get("class", "").split():
            day = date.fromisoformat(a["data-date"])
            if day in self.cells:
                raise ValueError("Duplicate calendar date")
            self.cells[day] = (a.get("id"), a.get("data-level"), a.get("data-count"))
        if tag == "tool-tip" and a.get("for"):
            self.tip_id = a["for"]
            self.parts = []

    def handle_data(self, data):
        self.text.append(data)
        if self.tip_id:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip_id:
            self.tips[self.tip_id] = "".join(self.parts)
            self.tip_id = None

def parse_calendar(html, today):
    p = CalendarParser()
    p.feed(html)
    dates = sorted(p.cells)
    if not 350 <= len(dates) <= 370 or dates[-1] not in (today, today-timedelta(days=1), today+timedelta(days=1)):
        raise ValueError("Unexpected public calendar date range; refusing to replace stats")
    if any(b-a != timedelta(days=1) for a,b in zip(dates, dates[1:])):
        raise ValueError("Calendar has missing dates")
    counts = []
    for d in dates:
        cell, level, direct = p.cells[d]
        tip = p.tips.get(cell, "")
        m = re.search(r"\b([\d,]+)\s+contributions?\b", tip, re.I)
        if m:
            count = int(m.group(1).replace(",", ""))
        elif re.search(r"\bno contributions?\b", tip, re.I):
            count = 0
        elif direct is not None and direct.isdigit():
            count = int(direct)
        elif level == "0":
            count = 0
        else:
            raise ValueError(f"Unknown contribution count for {d}; refusing to undercount")
        if level in ("1","2","3","4") and count == 0:
            raise ValueError(f"Active calendar day {d} has no count")
        counts.append(count)

    total = sum(counts)
    headline = re.search(r"\b([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", " ".join(p.text), re.I)
    if headline and total != int(headline.group(1).replace(",", "")):
        raise ValueError("Calendar total differs from public headline; existing SVGs preserved")
    current = longest = run = 0
    for count in counts:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # Today may not have any contribution yet: count the streak through yesterday.
    end = len(dates)-1
    while end >= 0 and dates[end] > today:
        end -= 1
    if end >= 0 and dates[end] == today and counts[end] == 0:
        end -= 1
    for i in range(end, -1, -1):
        if counts[i] == 0:
            break
        current += 1
    return {"contributions": total, "current": current, "longest": longest}

def get_repos(login):
    repos = []
    for page in range(1, 101):
        url = f"https://api.github.com/users/{quote(login, safe='')}/repos?type=owner&per_page=100&page={page}"
        result = json.loads(get(url, api=True))
        if not isinstance(result, list):
            raise ValueError("Unexpected repository list")
        repos.extend(r for r in result if r.get("private") is False and r.get("owner",{}).get("login","").lower() == login.lower())
        if len(result) < 100:
            return repos
    raise ValueError("Repository list too large; existing SVGs preserved")

def collect(login, today):
    html = get(f"https://github.com/users/{quote(login, safe='')}/contributions")
    data = parse_calendar(html, today)
    repos = get_repos(login)
    languages = Counter()
    for repo in repos:
        # Exclude forks and the generated profile itself from language statistics.
        if repo.get("fork") or repo.get("name","").lower() == login.lower():
            continue
        name = quote(repo["name"],safe="")
        payload = json.loads(get(f"https://api.github.com/repos/{quote(login,safe='')}/{name}/languages",api=True))
        if not isinstance(payload,dict) or any(not isinstance(v,int) or v<0 for v in payload.values()):
            raise ValueError("Unexpected language API payload")
        languages.update(payload)
    ranked = sorted(((name,count) for name,count in languages.items() if count>0),key=lambda pair:(-pair[1],pair[0]))
    data.update(repositories=len(repos),stars=sum(r["stargazers_count"] for r in repos),languages=ranked)
    return data

def palette(dark):
    return ("#0b1429","#142447","#344e7c","#f5f4ec","#b4c6e4",["#e9394f","#3d74c1","#f2a1aa","#729cdb","#903047","#a3b8d8"]) if dark else ("#ffffff","#edf2f9","#c5d1e7","#142347","#526586",["#bd1733","#2455a3","#dc7b87","#6a8fc8","#853249","#a5b6d0"])


def render(data, dark, changed):
    bg,panel,stroke,fg,muted,colors=palette(dark)
    p=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 335" width="1000" height="335" role="img" aria-label="REIVAL public GitHub statistics">',
       f'<rect x="1" y="1" width="998" height="333" rx="16" fill="{bg}" stroke="{stroke}"/>']
    def text(x,y,value,size=15,color=fg,weight="400",anchor="start"):
        p.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')
    text(32,42,"Development activity",24,colors[0],"700")
    text(968,42,"PUBLIC PROFILE / REIVAL",12,muted,"600","end")
    metrics=[("Contributions",data["contributions"],"Rolling 12 months"),
             ("Current streak",data["current"],"Days"),
             ("Longest streak",data["longest"],"Days · last 12 months"),
             ("Repositories",data["repositories"],"Public · owned"),
             ("Total stars",data["stars"],"Public repositories")]
    for i,(label,n,desc) in enumerate(metrics):
        x=32+i*189
        p.append(f'<rect x="{x}" y="67" width="180" height="99" rx="9" fill="{panel}" stroke="{stroke}"/>')
        text(x+13,91,label,13,muted,"600")
        text(x+13,125,f"{n:,}",27,colors[0] if i==0 else fg,"700")
        text(x+13,148,desc,11,muted)
    text(32,199,"Repository languages",16,fg,"700")
    text(968,199,"Public, non-fork · code bytes",12,muted,"400","end")
    languages=data["languages"]
    total=sum(v for _,v in languages)
    top=list(languages[:5])
    if len(languages)>5:
        top.append(("Other",sum(v for _,v in languages[5:])))
    if total:
        offset=32.0
        for i,(lang,n) in enumerate(top):
            w=936*n/total
            p.append(f'<rect x="{offset:.3f}" y="212" width="{w:.3f}" height="9" fill="{colors[i]}"/>')
            offset+=w
        for i,(lang,n) in enumerate(top):
            x=32+(i%3)*315
            y=246+(i//3)*23
            shown=lang if len(lang)<=22 else lang[:19]+"…"
            p.append(f'<circle cx="{x+5}" cy="{y-4}" r="4.5" fill="{colors[i]}"/>')
            text(x+16,y,shown,13,fg)
            text(x+280,y,f"{n/total*100:.1f}%",13,muted,"400","end")
    else:
        text(32,249,"No public language data",13,muted)
    p.append(f'<path d="M32 290H968" stroke="{stroke}"/>')
    text(32,313,"Updated when data changes · GitHub public calendar + REST API",11,muted)
    text(968,313,f"Data changed: {changed} UTC",11,muted,"400","end")
    p.append("</svg>")
    return "\n".join(p)+"\n"

def main():
    login=os.environ.get("GITHUB_USERNAME","icebear740")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}",login):
        raise ValueError("Invalid GitHub username")
    today=datetime.now(timezone.utc).date()
    data=collect(login,today)
    digest=sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    state=ASSETS/"stats-state.json"
    try:
        old=json.loads(state.read_text())
    except (OSError,ValueError):
        old={}
    changed=old.get("changed") if old.get("digest")==digest else None
    if not changed or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",changed):
        changed=today.isoformat()
    ASSETS.mkdir(parents=True,exist_ok=True)
    # Collect ALL data before replacing any file; errors preserve prior assets.
    dark=render(data,True,changed)
    light=render(data,False,changed)
    for name,body in [("stats-dark.svg",dark),("stats-light.svg",light),
                      ("stats-state.json",json.dumps({"digest":digest,"changed":changed},indent=2)+"\n")]:
        path=ASSETS/name
        tmp=path.with_suffix(path.suffix+".tmp")
        tmp.write_text(body,encoding="utf-8")
        tmp.replace(path)
    print("Generated public profile stats successfully")

if __name__=="__main__":
    main()
