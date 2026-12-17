"""Everything you might want to change is in settings.json. This file only reads it."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = {
    "anchor": "Hugh Blue", "anchor_title": "TPN News Anchor",
    "dash": "Dash", "dash_title": "TPN Traffic",
    "zone": "America/Los_Angeles",          # whose calendar the show goes by
    "news_minutes": 10, "traffic_minutes": 5,
    "stories": 24,                          # the most stories in one trip around the rundown
    "settle_minutes": 30,                   # a story must have stood on its source page this long
    "hours": 40,                            # older news than this is dropped
    "writer": "auto",                       # auto: Claude when there's a key, otherwise plain. plain: never use Claude
    "claude_daily_usd": 0.25,               # the most Claude may cost in a day, in dollars. It replaces daily_usd, which is ignored now, so PCs set up earlier get the lower limit too
    "cities": ["la", "london", "hongkong"],
}


def load():
    s = dict(DEFAULT)
    try:
        with open(os.path.join(ROOT, "settings.json"), encoding="utf-8") as f: s.update(json.load(f))
    except (OSError, ValueError) as e:
        print("settings.json could not be read, using the usual settings:", e, flush=True)
    try:
        with open(os.path.join(ROOT, ".env"), encoding="utf-8-sig") as f:
            for line in f:
                k, _, v = line.strip().partition("=")
                if k and not k.startswith("#") and v.strip(): os.environ.setdefault(k.strip(), v.strip().strip('"'))
    except OSError: pass
    return s


HOME = os.environ.get("TPN_NEWS_HOME") or os.path.join(ROOT, "newsdata")
