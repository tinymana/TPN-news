"""Puts the show together: what comes after what. Returns segments, each a short list of lines."""
import datetime
from zoneinfo import ZoneInfo
from . import writer as W
MONEY = ("business and economy",); SPORT = ("sports",)


def build(S, stories, scripts, reports, history, quakes=(), now=None):
    now = now or datetime.datetime.now(ZoneInfo(S["zone"])); turn = now.strftime("%Y-%m-%d") + str(now.hour // 3); L = W.line; say = lambda bank, *k: W.fill(W.pick(bank, turn, *k), S, now)
    cat = lambda s: s["category"].lower(); sport = [s for s in stories if cat(s) in SPORT]; money = [s for s in stories if cat(s) in MONEY]; rest = [s for s in stories if s not in sport and s not in money]
    top, more = spread(rest)[:5], spread(rest)[5:]; out = []
    def seg(id, kind, title, lines, **k): out.append({"id": id, "kind": kind, "title": title, "lines": lines, **k})
    def story(s, lead=None):
        c = scripts[s["id"]]; seg("story-" + s["id"], "story", s["category"], ([L("anchor", lead, "plain", shot="wide")] if lead else []) + c["lines"], story=s["id"])
    def traffic(sad):
        seg("toss-" + turn, "toss", "Traffic", [L("anchor", say(W.SOBER if sad else W.TO_DASH, "d"), "plain" if sad else "warm", shot="wide")]); seg(f"traffic-{int(max(r['at'] for r in reports))}", "traffic", "TPN Traffic", W.dash(S, reports, now, turn)); seg("back-" + turn, "back", "Traffic", [L("anchor", say(W.FROM_DASH, "b"), "warm", shot="single")])
    heads = [scripts[s["id"]]["headline"] for s in (top[:2] + (money or more)[:1])]
    seg("open-" + turn, "open", "TPN News", [L("anchor", say(W.OPEN, "o"), "warm", shot="push")] + ([L("anchor", say(W.TEASE, "t") + " " + heads[0] + ".", "plain", shot="tease", tease=0)] + [L("anchor", h + ".", "plain", shot="tease", tease=n) for n, h in enumerate(heads[1:], 1)] if heads else []), tease=[s["id"] for s in (top[:2] + (money or more)[:1])])
    order = top + more[:7]; grave = lambda s: s["grave"]
    # traffic is a comedy spot, so it goes after a story that isn't a sad one: the first chance after the third story
    at = next((n for n in range(3, len(order) + 1) if not grave(order[n - 1])), min(5, len(order)))
    for n, s in enumerate(order, 1):
        story(s, say(W.WORLD, "w") if n == len(top) + 1 else None)
        if n == at and reports: traffic(grave(s))
    if not order and reports: traffic(False)
    if quakes:
        q = quakes[0]; seg(f"quake-{int(q['at'])}", "quake", "Earthquakes", [L("anchor", f"The US Geological Survey has recorded a magnitude {q['mag']} earthquake {q['where'] if q['where'].startswith('near') else 'in the area of ' + q['where']} in the last day.", "grave")], quake=q)
    for n, s in enumerate(money): story(s, say(W.MONEY, "m") if n == 0 else None)
    seg("light-" + turn, "light", "TPN News", [L("anchor", say(W.LIGHTER, "l"), "warm", shot="single")]) if out[-1]["kind"] != "quake" and not (stories and money and next(s for s in stories if s["id"] == money[-1]["id"])["grave"]) else None
    for n, s in enumerate(more[7:]): story(s, "More from around the world." if n == 0 else None)
    for n, s in enumerate(sport): story(s, say(W.SPORT, "s") if n == 0 else None)
    if history: seg("day-" + now.strftime("%m%d"), "history", "On this day", [L("anchor", say(W.DAY, "h"), "warm", shot="wide")] + [L("anchor", f"{'In ' + str(h['year'])}: {h['text'].rstrip('.')}.", "warm", year=h["year"]) for h in history])
    seg("close-" + turn, "close", "TPN News", [L("anchor", say(W.CLOSE, "c"), "warm", shot="wide")])
    return out


def spread(stories):
    """Strongest first, but never three from the same section in a row."""
    left, out = list(stories), []
    while left:
        last = [s["category"] for s in out[-2:]]
        n = next((s for s in left if not (len(last) == 2 and last[0] == last[1] == s["category"])), left[0]); left.remove(n); out.append(n)
    return out
