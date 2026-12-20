"""Post tonight's HitRateHub NBA props PDF to the stat-sheet Discord channel, tagging @everyone.

Due time each game day: 20:00 UK, or 2 hours before the first tip-off if that game starts before 22:00 UK.
Run it a few times in the evening; it posts once per slate (data/sheet_posted.txt) once the slate is due.
Needs the DISCORD_WEBHOOK_STATSHEETS secret; without it, builds the PDF and prints what it would post.
Usage: python scripts/sheet_post.py [--force]
"""
import datetime as dt, glob, json, os, subprocess, sys, urllib.request, uuid
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
from config import DATA

UK = ZoneInfo("Europe/London")
SENT = os.path.join(DATA, "sheet_posted.txt")
EARLY = 15  # minutes; the cron runs at :50, so a 20:00 slot posts from 19:45


def slate(sched, now):
    """Next US game date whose first tip is still ahead (or under way <3h), with its first tip."""
    by = {}
    for g in sched:
        t = dt.datetime.fromisoformat(g["utc"].replace("Z", "+00:00"))
        by.setdefault(g["us_date"], []).append(t)
    for d in sorted(by):
        first = min(by[d])
        if first > now - dt.timedelta(hours=3):
            return d, first
    return None, None


def due(first):
    """20:00 UK on the evening of the slate, or 2h before the first tip if that's earlier."""
    loc = first.astimezone(UK)
    evening = (loc - dt.timedelta(hours=6)).date()          # a 00:30 tip belongs to the previous evening
    eight = dt.datetime.combine(evening, dt.time(20, 0), UK)
    return min(eight, loc - dt.timedelta(hours=2))


def post(hook, path, text):
    b = uuid.uuid4().hex
    payload = json.dumps({"content": text, "allowed_mentions": {"parse": ["everyone"]}})
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n{payload}\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"{os.path.basename(path)}\"\r\n"
            f"Content-Type: application/pdf\r\n\r\n").encode() + open(path, "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(hook, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "HitRateHub"})
    urllib.request.urlopen(req, timeout=30).read()


def main():
    force = "--force" in sys.argv
    now = dt.datetime.now(dt.timezone.utc)
    _, _, _, _, _, _, sched = build.load()
    d, first = slate(sched, now)
    if not d:
        print("No upcoming games"); return
    when = due(first)
    sent = open(SENT).read().split() if os.path.exists(SENT) else []
    print(f"Slate {d}: first tip {first.astimezone(UK):%a %H:%M} UK, due {when.astimezone(UK):%a %H:%M} UK")
    if d in sent and not force:
        print("Already posted"); return
    if now < when - dt.timedelta(minutes=EARLY) and not force:
        print("Not due yet"); return
    if now >= first and not force:
        print("First game has started; not posting"); return
    prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
    out = os.path.join("out", "sheet", d); os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "night_pdf.py"), d, out, prev], check=True)
    pdf = sorted(glob.glob(os.path.join(out, "*HitRateHub NBA.pdf")))[-1]
    text = "@everyone **NBA STAT SHEETS**"
    hook = os.environ.get("DISCORD_WEBHOOK_STATSHEETS")
    if not hook:
        print("DISCORD_WEBHOOK_STATSHEETS not set; built", pdf, "- not posting"); return
    post(hook, pdf, text)
    with open(SENT, "a") as f:
        f.write(d + "\n")
    print("Posted", os.path.basename(pdf))


if __name__ == "__main__":
    main()
