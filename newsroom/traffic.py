"""Dash's traffic desk. Real reports from the people who run the roads, and nothing else:
   Los Angeles  California Highway Patrol incidents, Caltrans cameras
   London       Transport for London road reports and cameras
   Hong Kong    Transport Department traffic news and cameras
None of these needs a key. Only the kind of report, the road and the place are read: never the notes, which can hold private details."""
import datetime, html, json, re, time
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
from .gather import get, clean
CITY = {
    "la": {"name": "Los Angeles", "zone": "America/Los_Angeles", "box": [33.70, -118.68, 34.33, -117.72], "credit": "California Highway Patrol, Caltrans"},
    "london": {"name": "London", "zone": "Europe/London", "box": [51.32, -.52, 51.70, .28], "credit": "Powered by TfL Open Data. Contains OS data © Crown copyright"},
    "hongkong": {"name": "Hong Kong", "zone": "Asia/Hong_Kong", "box": [22.19, 113.86, 22.53, 114.32], "credit": "Transport Department, data.gov.hk"},
}
inside = lambda b, lat, lon: b[0] <= lat <= b[2] and b[1] <= lon <= b[3]
WAY = {"N": "northbound", "S": "southbound", "E": "eastbound", "W": "westbound"}
# what each kind of report is called on air: (words, colour, how much it matters, may Dash joke near it?)
CHP = [(r"1144|fatal", ("a serious crash", "red", 9, False)), (r"sig ?alert", ("a SigAlert", "red", 9, True)), (r"1179|1180|ambulance|major inj", ("a crash with an ambulance on the way", "red", 8, False)), (r"1181|minor inj", ("a crash with minor injuries", "red", 7, False)),
       (r"1183|unkn inj", ("a crash, details still coming in", "red", 6, False)), (r"1182|no inj|20002", ("a fender bender, nobody hurt", "amber", 5, True)), (r"1166|signal", ("a traffic light that's out", "amber", 4, True)), (r"fire", ("a fire near the road", "red", 7, False)),
       (r"closure|road/?weather|1013", ("a road closure", "red", 6, True)), (r"animal", ("an animal in the road", "amber", 5, True)), (r"1125|hazard|debris", ("a hazard in the lanes", "amber", 4, True)), (r"czp|construction|mzp", ("construction", "amber", 2, True))]


def la_road(t):
    """'I405 N / Sunset Blvd Ofr' -> ('the 405', 'northbound', 'Sunset Boulevard')"""
    a, _, b = t.partition("/"); m = re.match(r"\s*(?:I|Us|Sr|SR|US|Ca)-?\s?(\d+)\s*([NSEW])?\b", a)
    if not m: return None
    n = re.match(r"\s*(?:I|Us|Sr|SR|US|Ca)-?\s?(\d+)", b)
    if n: return f"the {m[1]}", WAY.get(m[2] or "", ""), f"the {n[1]}"
    b = re.sub(r"\b(?:Ofr|Onr|Con|Oc|Uc|[NSEW]b)\b.*$", "", b.strip()); b = re.sub(r"^(\w+) - .*", r"\1", b)
    for x, y in (("Blvd", "Boulevard"), ("Ave", "Avenue"), ("St", "Street"), ("Rd", "Road"), ("Dr", "Drive"), ("Pkwy", "Parkway"), ("Hwy", "Highway"), ("Cyn", "Canyon"), ("Wy", "Way"), ("Ln", "Lane"), ("Pl", "Place"), ("Ctr", "Center"), ("Ft", "Foot")): b = re.sub(rf"\b{x}\b", y, b)
    b = re.sub(r"^([NSEW])\s", lambda k: {"N": "North ", "S": "South ", "E": "East ", "W": "West "}[k[1]], b).strip()
    return f"the {m[1]}", WAY.get(m[2] or "", ""), b


def la(raw):
    out, q = [], lambda e, n: (e.findtext(n) or "").strip().strip('"').strip()
    now = datetime.datetime.now(ZoneInfo("America/Los_Angeles")).replace(tzinfo=None)
    for e in ET.fromstring(raw).iter("Log"):
        try: lat, lon = (int(x) / 1e6 for x in q(e, "LATLON").split(":")); lon = -lon
        except ValueError: continue
        if not inside(CITY["la"]["box"], lat, lon): continue
        kind, road = q(e, "LogType"), la_road(q(e, "Location")); hit = next((v for k, v in CHP if re.search(k, kind, re.I)), None)
        if not hit or not road: continue
        try: at = datetime.datetime.strptime(q(e, "LogTime"), "%b %d %Y %I:%M%p")
        except ValueError: at = now
        if (now - at).total_seconds() > 5 * 3600: continue
        what, color, weight, light = hit; name, way, near = road
        out.append({"id": e.get("ID"), "what": what, "color": color, "weight": weight - (now - at).total_seconds() / 7200, "light": light, "road": " ".join(x for x in (name, way) if x), "near": near, "lat": lat, "lon": lon, "at": at.strftime("%I:%M %p").lstrip("0")})
    return out


def title(t): return re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda m: m[0][:1].upper() + m[0][1:].lower(), t)


def london(raw):
    out = []
    for d in json.loads(raw):
        if str(d.get("status", "")).lower() in ("scheduled", "recently cleared", "cleared"): continue
        text = html.unescape(d.get("comments") or "").strip(); m = re.match(r"^\[?(\w+)\]?\s*(.+?)\s*\((\w[\w ]*)\)\s*(?:at the junction of|between|near|from)?\s*(.*?)\s+-\s+(.*)$", text)
        if not m: continue
        road, street, way, near, what = m.groups(); lon, lat = json.loads(d["point"]); sev = {"Severe": 9, "Serious": 8, "Moderate": 6}.get(d.get("severity"), 3)
        near = re.sub(r"\[[^\]]*\]\s*", "", near); near = re.split(r" and ", near)[0] if "between" in text else near
        live = "ollision" in (d["category"] + str(d.get("subCategory"))); closed = re.search(r"\bclosed|\bblocked", what, re.I)
        out.append({"id": d["id"], "what": ("a collision" if live else "a slip road closed for works" if closed and "slip" in what else "a lane closed for works" if re.search(r"lane", what, re.I) and closed else "a closure" if closed else "a lane restriction" if re.search(r"lane|reduced", what, re.I) else "roadworks"), "color": "red" if sev >= 8 or live else "amber", "weight": sev + (2 if live else 0) + (.5 if "Thames Water" in what else 0),
                    "light": not live, "road": f"the {road}, {title(street) if street.isupper() else street}", "way": way.lower(), "near": near.strip(" ."), "lat": lat, "lon": lon, "status": clean(d.get("currentUpdate") or "").split(". ")[0].strip(" ."), "at": ""})
    return [o for o in out if inside(CITY["london"]["box"], o["lat"], o["lon"])]


HK_AT = {"Gloucester Road": (22.2806, 114.1765), "Tuen Mun Road": (22.368, 114.03), "Tolo Highway": (22.43, 114.198), "Cross Harbour Tunnel": (22.291, 114.182), "Cross-Harbour Tunnel": (22.291, 114.182), "Lion Rock Tunnel": (22.355, 114.175), "Island Eastern Corridor": (22.2905, 114.21), "Kwun Tong Bypass": (22.315, 114.215),
         "Kwun Tong Road": (22.319, 114.22), "Nathan Road": (22.312, 114.17), "Connaught Road Central": (22.2855, 114.157), "Canal Road": (22.278, 114.181), "Aberdeen Tunnel": (22.26, 114.18), "Western Harbour": (22.297, 114.152), "Eastern Harbour": (22.297, 114.225), "Prince Edward Road": (22.327, 114.185), "Lung Cheung Road": (22.34, 114.185),
         "Ching Cheung Road": (22.342, 114.15), "Tsing Ma Bridge": (22.351, 114.074), "North Lantau Highway": (22.315, 113.99), "Castle Peak Road": (22.37, 114.1), "Fanling Highway": (22.49, 114.12), "San Tin Highway": (22.48, 114.06), "Yuen Long Highway": (22.43, 114.01), "Tai Po Road": (22.385, 114.18), "Tate's Cairn": (22.36, 114.21), "Cheung Tsing": (22.35, 114.1), "West Kowloon Highway": (22.325, 114.148), "King's Road": (22.289, 114.2), "Pok Fu Lam Road": (22.265, 114.13)}


def hongkong(raw):
    out, q = [], lambda e, n: (e.findtext(n) or "").strip()
    for e in ET.fromstring(raw).iter("message"):
        road, text = q(e, "LOCATION_EN"), clean(q(e, "CONTENT_EN"))
        if not road or not text: continue
        over = q(e, "INCIDENT_STATUS_EN").upper() == "CLOSED"; kind = q(e, "INCIDENT_DETAIL_EN").lower(); at = next((v for k, v in HK_AT.items() if k in road), None)
        try: at = (float(q(e, "LATITUDE")), float(q(e, "LONGITUDE")))
        except ValueError: pass
        crash = "accident" in kind; near = q(e, "NEAR_LANDMARK_EN") or q(e, "BETWEEN_LANDMARK_EN"); to = q(e, "DIRECTION_EN")
        out.append({"id": q(e, "INCIDENT_NUMBER"), "what": ("lanes open again after a traffic accident" if crash else "lanes open again") if over else "a traffic accident" if crash else f"a {kind}" if kind else "a delay", "color": "green" if over else "red", "weight": 3 if over else 8, "light": not crash, "cleared": over,
                    "road": road, "way": f"{to}-bound" if to else "", "near": near, "lat": at and at[0], "lon": at and at[1], "at": q(e, "ANNOUNCEMENT_DATE")[11:16]})
    return out


def cams_la():
    out = []
    for d in json.loads(get("https://cwwp2.dot.ca.gov/data/d7/cctv/cctvStatusD07.json", 60))["data"]:
        c = d["cctv"]; l = c["location"]; u = c["imageData"]["static"]["currentImageURL"]
        if c.get("inService") == "true" and u.startswith("http") and (m := re.match(r"(?:I|US|SR)-?(\d+)", l.get("route", ""))): out.append({"id": f"la{c['index']}", "name": f"{l['route']} at {clean(l['locationName']).split(' : ')[-1].split('(')[0].strip()}"[:34], "url": u, "lat": float(l["latitude"]), "lon": float(l["longitude"])})
    return out


def cams_london():
    out = []
    for p in json.loads(get("https://api.tfl.gov.uk/Place/Type/JamCam", 60)):
        x = {a["key"]: a["value"] for a in p["additionalProperties"]}
        if x.get("available", "true") == "true" and x.get("imageUrl"): out.append({"id": "ld" + re.sub(r"\W", "", p["id"])[-12:], "name": p["commonName"][:34], "url": x["imageUrl"], "lat": p["lat"], "lon": p["lon"]})
    return out


HK_CAMS = [("H207F", "Cross Harbour Tunnel", 22.283, 114.181), ("H110F", "Connaught Road Central", 22.287, 114.152), ("H106F", "Exchange Square", 22.284, 114.158), ("H138F", "Cotton Tree Drive", 22.277, 114.162)]
def cams_hongkong(): return [{"id": "hk" + k, "name": n, "url": f"https://tdcctv.data.one.gov.hk/{k}.JPG", "lat": a, "lon": b} for k, n, a, b in HK_CAMS]


URL = {"la": "https://media.chp.ca.gov/sa_xml/sa.xml", "london": "https://api.tfl.gov.uk/Road/all/Disruption", "hongkong": "https://www.td.gov.hk/en/special_news/trafficnews.xml"}
READ, CAMS = {"la": la, "london": london, "hongkong": hongkong}, {"la": cams_la, "london": cams_london, "hongkong": cams_hongkong}
_cams = {}


def report(c, raw=None, cams=True):
    """One city's roads right now."""
    I = sorted(READ[c](raw or get(URL[c], 60, 40_000_000)), key=lambda i: -i["weight"]); out = {"city": c, "name": CITY[c]["name"], "zone": CITY[c]["zone"], "credit": CITY[c]["credit"], "at": time.time(), "count": len([i for i in I if not i.get("cleared")]), "incidents": I[:14], "cams": []}
    if cams:
        try:
            if c not in _cams or time.time() - _cams[c][0] > 6 * 3600: _cams[c] = (time.time(), CAMS[c]())
            all_ = _cams[c][1]; near = [i for i in I if i["lat"]][:3]; pick = []
            for i in near + [{"lat": sum(CITY[c]["box"][::2]) / 2, "lon": sum(CITY[c]["box"][1::2]) / 2}] * 3:
                left = [k for k in all_ if k not in pick]
                if left and len(pick) < 3: pick.append(min(left, key=lambda k: (k["lat"] - i["lat"]) ** 2 + (k["lon"] - i["lon"]) ** 2))
            out["cams"] = pick
        except Exception as e: print("cameras", c, e, flush=True)
    return out
