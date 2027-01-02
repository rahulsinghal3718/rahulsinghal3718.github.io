"""Once a day: write the newest public YouTube videos of Rahul Singhal to latest.json.
To keep a video off the website, add its ID to the "hide" list in latest-settings.json."""
import datetime, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

CHANNEL = "UCNyXlZ2FXI6tMGhJS9PntbQ"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COUNT = 6
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def clean(title):
    t = re.sub(r"#\w+", "", title)
    t = re.sub(r"\|\s*(Rahul Singhal|Richa Global Sales)\b", "", t)
    return re.sub(r"\s+", " ", t).strip(" |-")


def parse(xml, hide=()):
    out = []
    for e in ET.fromstring(xml).findall("a:entry", NS):
        vid = e.find("yt:videoId", NS).text
        title = clean(e.find("a:title", NS).text or "")
        if vid not in hide and title and re.fullmatch(r"[\w-]{11}", vid):
            when = datetime.datetime.fromisoformat(e.find("a:published", NS).text).astimezone(IST)
            out.append((when, {"id": vid, "title": title, "date": when.strftime("%Y-%m-%d")}))
    return [v for _, v in sorted(out, key=lambda x: x[0], reverse=True)[:COUNT]]


def add_covers(videos, old):
    """Thirteen covers, each a different scene, with the founder's own photos. A video keeps its cover; no two on the page are the same."""
    used = [old[v["id"]] for v in videos if old.get(v["id"])]
    last = next((old[v["id"]] for v in videos if old.get(v["id"])), 0)
    for v in reversed(videos):
        c = old.get(v["id"])
        if not c:
            c = last
            for _ in range(13):
                c = c % 13 + 1
                if c not in used:
                    break
            used.append(c)
            last = c
        v["cover"] = c


def fetch():
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL
    for i in range(6):
        try:
            return urllib.request.urlopen(url, timeout=30).read()
        except Exception as err:
            print("try", i + 1, err)
            time.sleep(20 * (i + 1))
    sys.exit("YouTube did not answer; the website keeps yesterday's list.")


if __name__ == "__main__":
    hide = json.load(open(os.path.join(ROOT, "latest-settings.json")))["hide"]
    videos = parse(fetch(), hide)
    if len(videos) < 3:
        sys.exit("Too few videos found; the website keeps yesterday's list.")
    try:
        old = {v["id"]: v.get("cover") for v in json.load(open(os.path.join(ROOT, "latest.json"), encoding="utf-8"))["videos"]}
    except Exception:
        old = {}
    add_covers(videos, old)
    ist = datetime.datetime.now(IST)
    with open(os.path.join(ROOT, "latest.json"), "w", encoding="utf-8") as f:
        json.dump({"updated": ist.strftime("%Y-%m-%d"), "videos": videos}, f, ensure_ascii=False, indent=1)
    print("saved", len(videos), "videos")
