"""Collects the news.

The backbone is Wikipedia's Current Events page: people all over the world write one plain sentence per story, with a link to the
report behind it. It's free to reuse with credit (CC BY-SA 4.0). News feeds are read for their headlines only, to see which stories
other newsrooms are running. They never go on air in their own words.

Rules here: no source, no story. And a story has to have stood on the page for half an hour, so a prank edit doesn't make the news."""
import concurrent.futures, datetime, hashlib, html, json, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from . import places
UTC = datetime.timezone.utc
AGENT = "TPNNews/1.0 (https://github.com/tinymana/TPN-news; a puppet newscast)"
WIKI = "https://en.wikipedia.org/w/api.php?"
FEEDS = [("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"), ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"), ("DW", "https://rss.dw.com/rdf/rss-en-world"),
         ("France 24", "https://www.france24.com/en/rss"), ("NPR", "https://feeds.npr.org/1004/rss.xml")]
QUAKES = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"


def get(url, timeout=25, limit=8_000_000):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=timeout) as r: return r.read(limit)
        except OSError as e:
            if n == 2 or getattr(e, "code", 0) in (401, 403, 404, 410): raise
            time.sleep(1.5 * (n + 1))


# ------------------------------------------------------------ Wikipedia's Current Events
def page(day, settled):
    """The day's page as it is now, and as it was half an hour ago: (now, then)."""
    q = lambda **k: json.loads(get(WIKI + urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "prop": "revisions", "rvprop": "content|timestamp", "rvslots": "main", "rvlimit": 1,
        "titles": f"Portal:Current events/{day.year} {day.strftime('%B')} {day.day}", **k})))["query"]["pages"][0].get("revisions", [])
    text = lambda r: r[0]["slots"]["main"]["content"] if r else ""
    now = text(q()); then = text(q(rvstart=(datetime.datetime.now(UTC) - datetime.timedelta(minutes=settled)).strftime("%Y-%m-%dT%H:%M:%SZ"), rvdir="older"))
    return now, then


LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]"); OUT = re.compile(r"\[(https?://[^\s\]]+)\s*([^\]]*)\]")
NAMES = {"AP": "the Associated Press", "AFP": "AFP", "BBC": "the BBC", "CNN": "CNN", "WSJ": "the Wall Street Journal", "NYT": "The New York Times", "AP News": "the Associated Press", "Associated Press": "the Associated Press", "Reuters": "Reuters", "BBC News": "BBC News", "BBC Sport": "BBC Sport", "DW": "DW", "UPI": "UPI"}


def clean(t):
    t = re.sub(r"<!--.*?-->|<ref.*?</ref>|<[^>]+>", "", t, flags=re.S)
    while (n := re.sub(r"\{\{[^{}]*\}\}", "", t)) != t: t = n
    t = OUT.sub("", t); t = LINK.sub(lambda m: m[2] if m[2] is not None else m[1], t); t = re.sub(r"'{2,}", "", html.unescape(t)).replace("\xa0", " ")
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\s+", " ", t)).strip()


def sources(t):
    out = []
    for u, n in OUT.findall(t):
        n = clean(n).strip("() "); n = re.sub(r"^.*\bvia\s+", "", n) if " via " in n else n; n = NAMES.get(n, n)
        if n and n.lower() not in [s["name"].lower() for s in out]: out.append({"name": n, "url": u})
    return out


def parse(wikitext, day):
    """One entry per reported event: its section, the topics above it, its words and its sources."""
    out, section, topics = [], "", {}
    for line in re.sub(r"<!--.*?-->", "", wikitext, flags=re.S).splitlines():
        if m := re.match(r"^(?:'''|;\s*)(.+?)(?:''')?\s*$", line): section, topics = clean(m[1]), {}; continue
        m = re.match(r"^(\*+)\s*(.+)$", line)
        if not m: continue
        deep, body = len(m[1]), m[2]; text = clean(body); src = sources(body)
        topics = {k: v for k, v in topics.items() if k < deep}
        if not src:
            if len(text) < 120: topics[deep] = text
            continue
        if len(text) < 30: continue
        out.append({"category": section, "topics": [topics[k] for k in sorted(topics)], "text": text, "sources": src, "links": [a for m in LINK.finditer(OUT.sub("", body)) for a in {m[1], m[2] or m[1]}], "day": day.isoformat()})
    return out


key = lambda t: re.sub(r"\W+", " ", t.lower()).strip()


def wikipedia(now, settled, days=3):
    out = []
    for n in range(days):
        d = (now - datetime.timedelta(days=n)).date()
        new, old = page(d, settled if n == 0 else min(settled, 30))
        ok = {key(i["text"]) for i in parse(old, d)}
        for k, i in enumerate(parse(new, d)):
            if key(i["text"]) in ok: out.append({**i, "spot": k})
    return out


# ------------------------------------------------------------ headlines from news feeds
def feed(name, url):
    out, local = [], lambda e: e.tag.rsplit("}", 1)[-1]
    for it in (e for e in ET.fromstring(get(url)).iter() if local(e) in ("item", "entry")):
        f = {}
        for c in it: f.setdefault(local(c), (c.text or c.get("href") or "").strip())
        when = f.get("pubDate") or f.get("date") or f.get("updated") or ""
        try: at = parsedate_to_datetime(when)
        except (ValueError, TypeError):
            try: at = datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))
            except ValueError: continue
        if at.tzinfo is None: at = at.replace(tzinfo=UTC)
        link = f.get("link", "")
        if re.search(r"/(?:opinions?|video|podcasts?|gallery|program|features?)/", link): continue
        out.append({"source": name, "title": clean(f.get("title", "")), "gist": clean(html.unescape(f.get("description", "")))[:500], "url": link, "at": at.timestamp()})
    return out


STOP = set("the a an of in on at to for and or as by with from after over into is are be been was were has have had says say said will new more than at least his her its their who that this first people killed".split())
bag = lambda t: {w for w in re.findall(r"[a-z0-9']{3,}", t.lower()) if w not in STOP}


COMMON = set("the at in a an two three four five six seven eight nine ten strait sea president prime minister".split())


def same(a, b):
    """Are these two about the same thing? Counts shared words, and names count most."""
    x = bag(a) & bag(b); caps = lambda t: {w.lower() for w in re.findall(r"\b[A-Z][\w']{2,}", t)} - COMMON
    return len(x) >= 3 and len(caps(a) & caps(b)) >= 2


def twins(a, b):
    """One event written up twice: most of the shorter one's words are in the other."""
    x, y = bag(a), bag(b); return len(x & y) >= .55 * min(len(x), len(y))


# ------------------------------------------------------------ what may air
KEEP_OFF = re.compile(r"\b(?:rap(?:e|ed|es|ist)|sexual\w*|molest\w*|paedophil\w*|pedophil\w*|child abuse|suicide(?! bomb| attack| car)|self-harm|behead\w*|tortur\w*)\b", re.I)
GRAVE = re.compile(r"\b(?:kill\w*|dead|die[sd]?|deaths?|bod(?:y|ies)|wounded|injur\w*|massacre\w*|attack\w*|bomb\w*|explo\w*|shoot\w*|shot|shell\w*|strikes?|missile\w*|crash\w*|collaps\w*|earthquake|flood\w*|missing|murder\w*|hostage\w*|famine|outbreak|funeral|cremat\w*|execut(?:ed|ion)\w*|victims?|wildfire|hospitali[sz]ed|abduct\w*)\b", re.I)
WEIGHT = {"armed conflicts and attacks": 5, "disasters and accidents": 4.6, "politics and elections": 4, "international relations": 4.4, "business and economy": 3.8, "health and environment": 4.2, "law and crime": 3, "science and technology": 3.6, "arts and culture": 2.6, "sports": 2}


VERB = re.compile(r"\b(?:is|are|was|were|has|have|says?|signs?|wins?|votes?|elects?|announces?|kills|injures|strikes|hits|rescues|locates?|dies?|rises|increases|falls|sinks|launches|begins|ends|approves?|rejects?|resigns?|arrests|declares?|agrees?|finds?|opens|closes|becomes?|defeats|suspends?|bans|calls for|names|appoints?|takes|makes|reaches|accuses?|warns?|seizes?|captures?|withdraws?|confirms?|attacks|collapses|erupts|explodes|crashes)\b")


def headline(t, topic=""):
    """The first whole thought of a sentence, short enough for two lines on screen. Never cut mid-thought: the topic is used instead."""
    t = re.split(r"(?<=[a-z\d%”\")])[.]\s", t)[0].rstrip("."); t = re.sub(r"\s*\([^)]*\)", "", t); t = re.sub(r"^In [a-z][\w ]+, (\w)", lambda m: m[1].upper(), t)
    cuts = [m.start() for m in re.finditer(r", (?=\w)|; | – | (?=(?:following|bringing|after|when|amid|while|(?<!\d )with|due to|as a|that will|which|because|in order|during|despite)\s)", t) if VERB.search(t[:m.start()])] + [len(t)]
    short, long = [c for c in cuts if 38 <= c <= 80], [c for c in cuts if 80 < c <= 118]
    return t[:max(short) if short else min(long)].rstrip(" ,;:") if short or long else topic or t[:100].rsplit(" ", 1)[0]


def local_name(p): return ", ".join(dict.fromkeys(x for x in (p["name"], p["country"]) if x)) if p else ""


def stories(S, now=None):
    now = now or datetime.datetime.now(UTC); problems = []
    W = wikipedia(now, S["settle_minutes"]); F = []
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for (n, _), job in [(f, pool.submit(feed, *f)) for f in FEEDS]:
            try: F += job.result()
            except Exception as e: problems.append(f"{n}: {e}")
    F = [f for f in F if 0 <= now.timestamp() - f["at"] < S["hours"] * 3600]
    out, seen = [], []
    for i in W:
        old = (now.date() - datetime.date.fromisoformat(i["day"])).days
        if KEEP_OFF.search(i["text"]) or any(twins(i["text"], s["text"]) for s in out): continue
        if old > 0 and (now - datetime.datetime.combine(datetime.date.fromisoformat(i["day"]), datetime.time(12), UTC)).total_seconds() > S["hours"] * 3600: continue
        also = list(dict.fromkeys(f["source"] for f in F if same(i["text"], f["title"] + ". " + f["gist"])))
        p = places.find(i["text"], i["links"]) or places.find(" ".join(i["topics"]))
        topic = re.sub(r"^\d{4}(?:–\d{2,4})?\s+|\s*\([^)]*\)", "", i["topics"][-1]).strip() if i["topics"] else ""; topic = topic[:1].upper() + topic[1:]
        score = WEIGHT.get(i["category"].lower(), 3) + 1.6 * len(also) + .5 * (len(i["sources"]) - 1) - 1.7 * old - .04 * i["spot"]
        out.append({"id": hashlib.sha1(key(i["text"]).encode()).hexdigest()[:12], "category": i["category"], "topic": topic, "headline": headline(i["text"], topic), "text": i["text"], "sources": i["sources"], "also": also,
                    "grave": bool(GRAVE.search(i["text"])), "place": p, "where": local_name(p), "day": i["day"], "score": round(score, 2), "notes": [{"source": f["source"], "title": f["title"], "gist": f["gist"]} for f in F if same(i["text"], f["title"] + ". " + f["gist"])][:4]})
    out.sort(key=lambda s: -s["score"])
    return out[:S["stories"]], problems


def quakes():
    """Strong earthquakes in the last day, from the US Geological Survey."""
    out = []
    for f in json.loads(get(QUAKES))["features"]:
        p, (lon, lat, deep) = f["properties"], f["geometry"]["coordinates"]
        if (p.get("mag") or 0) >= 5.5 and p.get("status") == "reviewed": out.append({"mag": round(p["mag"], 1), "where": re.sub(r"^\d+ km \w+ of ", "near ", p["place"] or ""), "lat": lat, "lon": lon, "at": p["time"] / 1000, "url": p["url"]})
    return sorted(out, key=lambda q: -q["mag"])[:3]


def this_day(day):
    """Two cheerful or curious things that happened on this date. Wars and disasters are left out: this is the light bit."""
    d = json.loads(get(f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{day:%m}/{day:%d}")); bad = re.compile(GRAVE.pattern[:-3] + r"|war|battle|army|troops|invad\w*|coup|riot\w*|siege|hijack\w*|disaster|sentenced|convicted|slave\w*|genocide|nazi\w*|assassin\w*|rebel\w*|surrender\w*|militar\w*|massacre|arrest\w*)\b", re.I)
    ok = [{"year": e["year"], "text": clean(re.sub(r"\s*\((?:pictured|[^)]* pictured|[^)]*depicted)\)", "", e["text"]))} for e in d.get("selected", []) if not bad.search(e["text"]) and not KEEP_OFF.search(e["text"])]
    fun = re.compile(r"\b(?:first|film|song|album|record|flew|flight|launch\w*|opened|premiere\w*|patent\w*|invent\w*|discover\w*|published|game|museum|space\w*|olympic\w*|theatre|opera|ballet|television|radio)\b", re.I)
    return sorted(ok, key=lambda e: -bool(fun.search(e["text"])))[:2]
