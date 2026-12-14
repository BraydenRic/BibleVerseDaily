"""Instagram numbers for every posted Reel of the video accounts (read-only).

    python scripts/reel_stats.py              # table on screen + a dated snapshot in stats/
    python scripts/reel_stats.py --no-save

Why (user, 2026-12-13: "look at all my accounts and analyze … what's successful"): until then we
could only read likes; views/reach/shares/watch time need the `instagram_manage_insights` and
`read_insights` permissions. The token with them is FB_INSIGHTS_TOKEN in any account's local .env
(long-lived, never committed; made in Graph API Explorer with app Soft Spots Poser and all 5
Pages + 5 Instagram accounts ticked; see reelpost/README.md). Posting tokens are untouched.

What matters for reach (Instagram's head, Mosseri): watch time, likes per reach, and above all
sends/shares per reach for getting shown to non-followers. The table shows those per Reel.
Snapshots go to stats/YYYY-MM-DD.json so trends can be compared later.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GRAPH = "https://graph.facebook.com/v27.0"
ACCOUNTS = ["softspots", "endlessplace", "neverplaces", "samestreet", "88chimes"]
METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
           "ig_reels_avg_watch_time", "ig_reels_video_view_total_time"]


def insights_token():
    for acct in ACCOUNTS:
        env = ROOT / acct / ".env"
        if env.exists():
            for line in env.read_text().splitlines():
                if line.startswith("FB_INSIGHTS_TOKEN="):
                    return line.split("=", 1)[1].strip()
    sys.exit("no FB_INSIGHTS_TOKEN in any <account>/.env (see the docstring)")


def get(token, path, **params):
    params["access_token"] = token
    try:
        with urllib.request.urlopen(f"{GRAPH}/{path}?{urllib.parse.urlencode(params)}", timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


def collect(token):
    out = {}
    for acct in ACCOUNTS:
        state = ROOT / acct / "state.json"
        if not state.exists():
            continue
        rows = []
        for post in json.loads(state.read_text()).get("posted", []):
            if not post.get("media_id"):
                continue
            ins = get(token, f"{post['media_id']}/insights", metric=",".join(METRICS))
            values = ({d["name"]: d["values"][0]["value"] for d in ins.get("data", [])}
                      if "data" in ins else {"error": ins.get("error", {}).get("message", "?")})
            rows.append({"folder": post["folder"], "posted_at": post.get("posted_at"),
                         "permalink": post.get("permalink"), **values})
        out[acct] = rows
    return out


def show(data):
    for acct, rows in data.items():
        print(f"\n== {acct}")
        print(f"   {'reel':28} {'views':>6} {'reach':>6} {'likes':>5} {'shares':>6} {'saves':>5} {'avg watch':>9}")
        for r in rows:
            if "error" in r:
                print(f"   {r['folder'][:28]:28} error: {r['error'][:80]}")
                continue
            print(f"   {r['folder'][:28]:28} {r.get('views', 0):>6} {r.get('reach', 0):>6} {r.get('likes', 0):>5} "
                  f"{r.get('shares', 0):>6} {r.get('saved', 0):>5} {r.get('ig_reels_avg_watch_time', 0) / 1000:>8.1f}s")


if __name__ == "__main__":
    data = collect(insights_token())
    show(data)
    if "--no-save" not in sys.argv:
        snap = ROOT / "stats" / f"{date.today().isoformat()}.json"
        snap.parent.mkdir(exist_ok=True)
        snap.write_text(json.dumps(data, indent=1))
        print(f"\nsaved {snap.relative_to(ROOT)}")
