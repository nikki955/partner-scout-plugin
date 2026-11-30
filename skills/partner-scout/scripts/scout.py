"""Partner Scout: find public YouTube videos that teach Blotato, rank them, and build a review page.

Steps (Claude runs them in order, see SKILL.md):
  python scout.py fetch     search YouTube, save new candidates
  (Claude writes scores.json with the rubric)
  python scout.py rank      add recency, total, rank, pick the invite candidate
  (Claude writes one draft invite)
  python scout.py check     safety checks on everything in the output folder
  python scout.py report    build report.html, a review page that runs offline

Standard library only. The YouTube key comes from the YOUTUBE_API_KEY environment
variable or a .env file in the folder you run from. It is never printed.
"""
import argparse
import csv
import glob
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("SCOUT_OUT", "partner-scout-out")
DEFAULT_QUERIES = ["Blotato tutorial", "Blotato automation", "Blotato n8n"]
WINDOW_DAYS = 90
WEIGHTS = {"genuine_use": 3, "reproducible": 2, "audience_fit": 2, "recency": 1}
JUDGED = ("genuine_use", "reproducible", "audience_fit")
BANNED_IN_DRAFTS = ("$", "commission", "payment", "paid", "guarantee")

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles choke on emoji in titles
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_config():
    with open(os.path.join(HERE, "..", "config.json"), encoding="utf-8") as f:
        return json.load(f)


# ---------- key ----------
def youtube_key():
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        for path in (".env", ".env.txt"):
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        k, _, v = line.strip().partition("=")
                        if k.strip() == "YOUTUBE_API_KEY" and v.strip():
                            key = v.strip().strip('"').strip("'")
    if not key:
        sys.exit("NO_KEY: Set YOUTUBE_API_KEY, or put the line YOUTUBE_API_KEY=... in a .env file "
                 "in this folder. See the README for how to get a free key.")
    return key


# ---------- http ----------
def get_json(url, secret):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300]
    except Exception as e:
        msg = type(e).__name__
    raise RuntimeError(f"{url.split('?')[0]} failed: {msg.replace(secret, '***')}")


def yt(endpoint, params, key):
    qs = urllib.parse.urlencode({**params, "key": key})
    return get_json(f"https://www.googleapis.com/youtube/v3/{endpoint}?{qs}", key)


# ---------- text helpers ----------
VIDEO_ID_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<![\w/])\+?\(?\d{1,4}\)?(?:[\s.-]?\(?\d{2,4}\)?){2,4}(?![\w/])")
WHATSAPP_RE = re.compile(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=)/?\+?\d+", re.I)
AFFILIATE_RE = re.compile(r"blotato\.com\S*[?&](?:ref|via|aff)=", re.I)
SHORT_LINK_RE = re.compile(
    r"https?://(?:tinyurl\.com|bit\.ly|t\.co|rb\.gy|shorturl\.at|is\.gd|cutt\.ly|tiny\.cc|ow\.ly|"
    r"tolt\.link|tolt\.io|go\.blotato\.com|geni\.us|linktr\.ee|lnk\.bio|dub\.sh|short\.io)/[A-Za-z0-9_-]+", re.I)
UA = {"User-Agent": "Mozilla/5.0 (compatible; PartnerScout/1.0)"}


def video_id_from_url(url):
    m = VIDEO_ID_RE.search(url or "")
    return m.group(1) if m else None


def strip_contacts(text):
    text = EMAIL_RE.sub("[email removed]", text or "")
    text = WHATSAPP_RE.sub("[phone removed]", text)
    return PHONE_RE.sub(lambda m: "[phone removed]" if sum(c.isdigit() for c in m.group()) >= 7 else m.group(), text)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def resolve_short_link(url):
    """Where a short link points (one hop, not followed), or '' if unknown."""
    opener = urllib.request.build_opener(_NoRedirect)
    for method in ("HEAD", "GET"):  # some services refuse HEAD
        try:
            opener.open(urllib.request.Request(url, method=method, headers=UA), timeout=15)
        except urllib.error.HTTPError as e:
            if e.headers.get("Location"):
                return e.headers["Location"]
        except Exception:
            pass
    return ""


def is_affiliate(description, resolve=True):
    """True if the description has a Blotato referral link, also behind a short link."""
    if AFFILIATE_RE.search(description or ""):
        return True
    if resolve:
        for short in set(SHORT_LINK_RE.findall(description or "")):
            if AFFILIATE_RE.search(resolve_short_link(short)):
                return True
    return False


def recency_score(published_at, now=None):
    now = now or datetime.now(timezone.utc)
    days = (now - datetime.fromisoformat(published_at.replace("Z", "+00:00"))).days
    return 3 if days <= 30 else 2 if days <= 60 else 1 if days <= 90 else 0


def read_json(name, default):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(name, data):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------- fetch ----------
def cmd_fetch(args):
    key = youtube_key()
    cfg = load_config()
    os.makedirs(OUT, exist_ok=True)
    now = datetime.now(timezone.utc)
    after = (now - timedelta(days=args.days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    found = {}
    for q in args.query or DEFAULT_QUERIES:
        j = yt("search", {"part": "snippet", "type": "video", "maxResults": args.max,
                          "q": q, "publishedAfter": after, "order": "relevance"}, key)
        for item in j.get("items", []):
            found.setdefault(item["id"]["videoId"], q)
        print(f"Search '{q}': {len(j.get('items', []))} results")

    seen = set(read_json("seen.json", []))
    new_ids = [v for v in found if v not in seen]
    print(f"Unique videos: {len(found)}  Already seen on an earlier run: {len(found) - len(new_ids)}")

    details, channels = {}, {}
    for i in range(0, len(new_ids), 50):
        j = yt("videos", {"part": "snippet,statistics", "id": ",".join(new_ids[i:i + 50])}, key)
        for item in j.get("items", []):
            details[item["id"]] = item
    ch_ids = sorted({d["snippet"]["channelId"] for d in details.values()})
    for i in range(0, len(ch_ids), 50):
        j = yt("channels", {"part": "statistics", "id": ",".join(ch_ids[i:i + 50])}, key)
        for item in j.get("items", []):
            channels[item["id"]] = int(item.get("statistics", {}).get("subscriberCount") or 0)

    excluded = {c.lower() for c in cfg.get("exclude_channels", [])}
    must = re.compile(cfg.get("must_mention", "blotato"), re.I)
    candidates = read_json("candidates.json", [])
    added = off_topic = 0
    for vid in new_ids:
        seen.add(vid)
        d = details.get(vid)
        if not d:
            continue
        sn = d["snippet"]
        desc = sn.get("description", "")
        if not must.search(sn.get("title", "") + " " + desc + " " + " ".join(sn.get("tags", []))):
            off_topic += 1
            continue
        channel = sn.get("channelTitle", "")
        candidates.append({
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": sn.get("title", ""),
            "channel": channel,
            "channel_url": f"https://www.youtube.com/channel/{sn['channelId']}",
            "subscribers": channels.get(sn["channelId"], 0),
            "views": int(d.get("statistics", {}).get("viewCount") or 0),
            "published_at": sn["publishedAt"],
            "retrieved_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "found_by_query": found[vid],
            "language": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "",
            "description": strip_contacts(desc)[:2500],
            "existing_affiliate": is_affiliate(desc),
            "do_not_invite": channel.lower() in excluded,
        })
        added += 1

    write_json("seen.json", sorted(seen))
    write_json("candidates.json", candidates)
    unscored = [c["video_id"] for c in candidates if c["video_id"] not in {s["video_id"] for s in read_json("scores.json", [])}]
    print(f"New candidates: {added}  Dropped (Blotato not mentioned): {off_topic}")
    print(f"Total candidates: {len(candidates)}  Waiting for scores: {len(unscored)}")
    print(f"Saved to {os.path.join(OUT, 'candidates.json')}")


# ---------- rank ----------
def cmd_rank(args):
    cands = {c["video_id"]: c for c in read_json("candidates.json", [])}
    scores = {s["video_id"]: s for s in read_json("scores.json", [])}
    if not cands:
        sys.exit("No candidates. Run: scout.py fetch")
    missing = sorted(set(cands) - set(scores))
    if missing:
        sys.exit(f"NOT_SCORED: {len(missing)} candidates have no score yet: {', '.join(missing)}")
    problems = []
    for vid, s in scores.items():
        for k in JUDGED:
            v = s.get("scores", {}).get(k)
            if not isinstance(v, int) or not 0 <= v <= 3:
                problems.append(f"{vid}: {k} must be a whole number 0 to 3")
            if not (s.get("reasons", {}).get(k) or "").strip():
                problems.append(f"{vid}: {k} needs a one-line reason")
    if problems:
        sys.exit("BAD_SCORES:\n" + "\n".join(problems))

    now = datetime.now(timezone.utc)
    rows = []
    for vid, c in cands.items():
        s = scores[vid]
        sc = {k: s["scores"][k] for k in JUDGED}
        sc["recency"] = recency_score(c["published_at"], now)
        reasons = dict(s["reasons"])
        days = (now - datetime.fromisoformat(c["published_at"].replace("Z", "+00:00"))).days
        reasons["recency"] = f"Published {days} days ago."
        total = sum(sc[k] * WEIGHTS[k] for k in WEIGHTS)
        rows.append({**c, "scores": sc, "reasons": reasons, "total": total, "note": s.get("note", "")})

    rows.sort(key=lambda r: (r["total"], r["scores"]["genuine_use"], r["subscribers"], r["published_at"]),
              reverse=True)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    pick = next((r for r in rows if not r["existing_affiliate"] and not r["do_not_invite"]
                 and r["scores"]["genuine_use"] >= 2), None)
    write_json("ranked.json", {"generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "invite_pick": pick["video_id"] if pick else None, "rows": rows})

    cols = ["rank", "total", "title", "channel", "url", "subscribers", "published_at",
            "existing_affiliate", "do_not_invite", "genuine_use", "reproducible", "audience_fit",
            "recency", "top_reason", "note"]
    with open(os.path.join(OUT, "ranked.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            top = max(r["scores"], key=lambda k: r["scores"][k] * WEIGHTS[k])
            w.writerow({**r, **r["scores"], "top_reason": r["reasons"][top]})

    print("Top 5:")
    for r in rows[:5]:
        flag = "  [EXISTING AFFILIATE]" if r["existing_affiliate"] else ""
        flag += "  [DO NOT INVITE]" if r["do_not_invite"] else ""
        print(f"{r['rank']}. {r['total']}/24  {r['channel']}: {r['title']}{flag}")
    if pick:
        print(f"\nINVITE_PICK: {pick['video_id']}  {pick['channel']} ({pick['total']}/24)  {pick['url']}")
    else:
        print("\nINVITE_PICK: none (no unaffiliated candidate shows genuine use)")


# ---------- check ----------
def cmd_check(args):
    problems = []
    drafts = glob.glob(os.path.join(OUT, "drafts", "*.md"))
    for path in drafts:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if not text.startswith("STATUS: DRAFT, NOT SENT"):
            problems.append(f"{path}: must start with 'STATUS: DRAFT, NOT SENT'")
        for word in BANNED_IN_DRAFTS:
            if word in text.lower():
                problems.append(f"{path}: contains '{word}'. Invites make no money promises.")
    for path in glob.glob(os.path.join(OUT, "*.json")) + glob.glob(os.path.join(OUT, "*.csv")):
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
        if EMAIL_RE.search(text):
            problems.append(f"{path}: contains an email address")
        key = os.environ.get("YOUTUBE_API_KEY")
        if key and key in text:
            problems.append(f"{path}: contains the API key")
    print(f"Drafts checked: {len(drafts)}")
    if problems:
        sys.exit("CHECK_FAILED:\n" + "\n".join(problems))
    print("CHECK_OK: drafts are unsent, no money promises, no emails or keys in the output.")


# ---------- report ----------
def cmd_report(args):
    ranked = read_json("ranked.json", None)
    if not ranked:
        sys.exit("No ranking yet. Run: scout.py rank")
    drafts = {}
    for path in glob.glob(os.path.join(OUT, "drafts", "*.md")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        m = re.search(r"youtube\.com/watch\?v=([A-Za-z0-9_-]{11})", text)
        if m:
            drafts[m.group(1)] = text
    payload = {**ranked, "drafts": drafts, "weights": WEIGHTS}
    for r in payload["rows"]:
        r.pop("description", None)  # keep the page small; the scorecard reasons carry the substance
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    with open(os.path.join(HERE, "report_template.html"), encoding="utf-8") as f:
        page = f.read().replace("/*__SCOUT_DATA__*/null", data)
    out = os.path.join(OUT, "report.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"REPORT: {os.path.abspath(out)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="search YouTube and save new candidates")
    f.add_argument("--query", action="append", help="search text (repeat for more); default: 3 Blotato searches")
    f.add_argument("--days", type=int, default=WINDOW_DAYS)
    f.add_argument("--max", type=int, default=25, help="results per search, up to 50")
    sub.add_parser("rank", help="join scores, rank, pick the invite candidate")
    sub.add_parser("check", help="safety checks on the output folder")
    sub.add_parser("report", help="build report.html")
    args = ap.parse_args()
    try:
        {"fetch": cmd_fetch, "rank": cmd_rank, "check": cmd_check, "report": cmd_report}[args.cmd](args)
    except RuntimeError as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
