"""TPN News on the streaming PC. Start it with START_NEWS.bat, then point OBS at http://127.0.0.1:8007/studio/?obs
It answers only to this PC."""
import datetime, http.server, json, mimetypes, os, re, sys, threading, time, urllib.parse
import zoneinfo
from zoneinfo import ZoneInfo
zoneinfo.reset_tzpath([*zoneinfo.TZPATH, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tz")])          # Windows has no time zones of its own
from . import gather, rundown, settings, traffic, voice, writer
S = settings.load(); PORT = int(os.environ.get("TPN_NEWS_PORT", "8007")); ROOT = settings.ROOT; LOCK = threading.Lock()
N = {"stories": [], "at": 0, "tried": 0, "problems": [], "history": [], "history_day": None, "quakes": []}; T = {}; SHOW = {"segments": [], "made": 0}; booth = None; CAMS = {}
_file = os.path.join(settings.HOME, "news.json"); now = lambda: datetime.datetime.now(ZoneInfo(S["zone"]))


def save():
    try:
        os.makedirs(settings.HOME, exist_ok=True)
        with open(_file + ".tmp", "w", encoding="utf-8") as f: json.dump({"news": N, "traffic": T}, f)
        os.replace(_file + ".tmp", _file)
    except OSError as e: print("could not save:", e, flush=True)


def news_loop():
    while True:
        N["tried"] = time.time()
        try:
            st, bad = gather.stories(S)
            if st: N.update(stories=st, at=time.time(), problems=bad)
            else: N["problems"] = bad + ["No stories came back."]
        except Exception as e: N["problems"] = [f"Couldn't reach the news: {e}"]; print("news:", e, flush=True)
        for k, f in (("quakes", gather.quakes),):
            try: N[k] = f()
            except Exception as e: N[k] = []; print(k, e, flush=True)
        try:
            d = now().date()
            if N["history_day"] != d.isoformat(): N.update(history=gather.this_day(d), history_day=d.isoformat())
        except Exception as e: N["history"] = []; print("on this day:", e, flush=True)
        try: rebuild()
        except Exception as e: print("rundown:", repr(e), flush=True)
        save(); time.sleep(S["news_minutes"] * 60 if N["at"] == N["tried"] or time.time() - N["at"] < 60 else 60)


def traffic_loop():
    while True:
        for c in S["cities"]:
            try: T[c] = traffic.report(c)
            except Exception as e: print("traffic", c, e, flush=True)
        try: rebuild()
        except Exception as e: print("rundown:", repr(e), flush=True)
        time.sleep(S["traffic_minutes"] * 60)


def rebuild():
    """Works out the whole show again and sends the new lines to be recorded."""
    with LOCK:
        if time.time() - N["at"] > 12 * 3600: SHOW.update(segments=[], made=time.time()); return          # too old to call news
        sc = writer.scripts(S, N["stories"]); fresh = [T[c] for c in S["cities"] if c in T and time.time() - T[c]["at"] < 45 * 60]
        # Dash's segment is settled for ten minutes at a time, so it can be recorded before it's needed
        key = [int(time.time() // 600)]; 
        if SHOW.get("tkey") != key or not SHOW.get("reports"): SHOW.update(tkey=key, reports=json.loads(json.dumps(fresh)))
        new = rundown.build(S, N["stories"], sc, SHOW["reports"], N["history"], N["quakes"], now()); SHOW["next"], SHOW["scripts"] = new, sc; booth.want([l for s in order(new) for l in s["lines"]]); take()


def order(segs): return sorted(segs, key=lambda s: {"open": 0, "story": 1, "toss": 2, "traffic": 2, "back": 2}.get(s["kind"], 3))


def take():
    """What can go on air: every segment whose lines are all recorded. An old traffic report stays until the new one is ready."""
    segs, old = [], {s["kind"]: s for s in SHOW["segments"] if s["kind"] == "traffic" and time.time() - int(s["id"].split("-")[1]) < 45 * 60}
    for s in SHOW.get("next", []):
        L = [{**l, "voice": voice.name(l), "dur": voice.length(voice.name(l))} for l in s["lines"]]
        if all(l["dur"] for l in L): segs.append({**s, "lines": L})
        elif s["kind"] in old: segs.append(old[s["kind"]])
    kinds = {s["kind"] for s in segs}
    if "traffic" not in kinds: segs = [s for s in segs if s["kind"] not in ("toss", "back")]
    SHOW.update(segments=segs, made=time.time())
    live = {s.get("city") for x in segs if x["kind"] == "traffic" for s in x["lines"]}; CAMS.update({c["id"]: c["url"] for r in [*SHOW.get("reports", []), *T.values()] for c in r["cams"]})


def public():
    """Everything the studio page needs."""
    take(); sc = SHOW.get("scripts", {})
    return {"live": True, "now": time.time(), "updated": N["at"], "zone": S["zone"], "names": {"anchor": [S["anchor"], S["anchor_title"]], "dash": [S["dash"], S["dash_title"]]}, "segments": SHOW["segments"],
            "stories": {s["id"]: {k: s[k] for k in ("category", "topic", "text", "sources", "also", "grave", "place", "where", "day")} | {"headline": sc.get(s["id"], {}).get("headline", s["headline"])} for s in N["stories"]}, "traffic": {r["city"]: r for r in SHOW.get("reports", [])},
            "state": {"voice": booth.state if booth else "", "writer": writer.STATE, "spent": round(writer.spent(), 3), "problems": N["problems"], "waiting": len(booth.q) if booth else 0}}


_cam = {}
def camera(i):
    if i not in CAMS: return None
    if i not in _cam or time.time() - _cam[i][0] > 45: _cam[i] = (time.time(), gather.get(CAMS[i], 15, 3_000_000))
    return _cam[i][1]


class Page(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass

    def send(s, code, body, kind="application/json; charset=utf-8", keep=False):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        s.send_response(code); s.send_header("Content-Type", kind); s.send_header("Content-Length", str(len(body))); s.send_header("Cache-Control", "max-age=86400" if keep else "no-cache"); s.end_headers()
        try: s.wfile.write(body)
        except OSError: s.close_connection = True

    def do_GET(s):
        p = urllib.parse.unquote(urllib.parse.urlsplit(s.path).path); host = (s.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in ("127.0.0.1", "localhost"): return s.send(403, {"error": "this page only answers on this computer"})
        if p == "/": s.send_response(302); s.send_header("Location", "/studio/"); s.send_header("Content-Length", "0"); return s.end_headers()
        if p == "/health": return s.send(200, {"ok": True, "show": "tpn-news", "stories": len(N["stories"]), "ready": len(SHOW["segments"]), "updated": N["at"], "voice": booth.state if booth else "", "waiting": len(booth.q) if booth else 0, "writer": writer.STATE["writer"]})
        if p == "/api/show": return s.send(200, public())
        if m := re.fullmatch(r"/voice/([0-9a-f]{20})\.wav", p):
            try:
                with open(voice.path(m[1]), "rb") as f: return s.send(200, f.read(), "audio/wav", True)
            except OSError: return s.send(404, {"error": "not recorded"})
        if m := re.fullmatch(r"/cam/(\w+)\.jpg", p):
            try: b = camera(m[1])
            except Exception: b = None
            return s.send(200, b, "image/jpeg") if b and b[:2] == b"\xff\xd8" else s.send(404, {"error": "camera offline"})
        if p.endswith("/"): p += "index.html"
        f = os.path.realpath(os.path.join(ROOT, p.lstrip("/"))); ok = [os.path.realpath(os.path.join(ROOT, d)) + os.sep for d in ("studio", "site")]
        if not any(f.startswith(d) for d in ok) or not os.path.isfile(f): return s.send(404, {"error": "not found"})
        with open(f, "rb") as h: s.send(200, h.read(), {".js": "text/javascript", ".glb": "model/gltf-binary", ".woff2": "font/woff2", ".webp": "image/webp", ".hdr": "application/octet-stream"}.get(os.path.splitext(f)[1]) or mimetypes.guess_type(f)[0] or "application/octet-stream")


class Server(http.server.ThreadingHTTPServer): daemon_threads = True; allow_reuse_address = os.name != "nt"


def main():
    global booth
    try: srv = Server(("127.0.0.1", PORT), Page)
    except OSError: print(f"TPN News is already running at http://127.0.0.1:{PORT}/studio/"); return
    booth = voice.Booth()
    try:
        with open(_file, encoding="utf-8") as f: d = json.load(f); N.update(d["news"]); T.update(d["traffic"])
    except (OSError, ValueError, KeyError): pass
    for f in (news_loop, traffic_loop): threading.Thread(target=f, daemon=True).start()
    def sweep():
        while True: time.sleep(6 * 3600); voice.tidy({voice.name(l) for s in SHOW.get("next", []) for l in s["lines"]})
    threading.Thread(target=sweep, daemon=True).start()
    print(f"TPN News is running. In OBS, add a Browser source: http://127.0.0.1:{PORT}/studio/?obs", flush=True); srv.serve_forever()


if __name__ == "__main__": main()
