"""Finds where a story happened, so the map can go there."""
import json, os, re
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "places.json"), encoding="utf-8") as f: P = json.load(f)
C = P["countries"]; CITY = {c[0]: c for c in P["cities"]}
COUNTRY = {n: k for k, c in C.items() for n in c["names"]}
# a city only counts when the story links to it, or when it's a big name: too many towns share a word with something else
LOUD = {c["cap"][0] for c in C.values() if c.get("cap")} | {"New York", "Los Angeles", "Istanbul", "Mumbai", "Shanghai", "Sydney", "Karachi", "Lagos", "Dubai", "Geneva", "Hong Kong", "The Hague", "Gaza City", "Rafah", "Kharkiv", "Odesa", "Milan", "Munich", "Barcelona", "Toronto", "Chicago", "Houston", "Melbourne", "San Francisco", "Johannesburg", "Rio de Janeiro", "São Paulo"} | {c[0] for c in P["cities"][-52:]}
NOT = {"Best", "Male", "Nice", "Reading", "Most", "Bar", "Police", "Split", "Central", "University", "Of", "Victoria", "Mobile", "Hamilton"}
words = lambda t: re.compile(r"(?<![\w-])(" + "|".join(sorted(map(re.escape, t), key=len, reverse=True)) + r")(?![\w]|[- ](?:Saint|United|Agreement|Convention|Accord|FC|City))")
R_COUNTRY, R_LOUD = words(COUNTRY), words(LOUD - NOT)


def find(text, links=()):
    """{'name', 'country', 'lat', 'lon', 'id'} or None. The most exact place the story itself names."""
    seen = {}
    for m in R_COUNTRY.finditer(text): seen.setdefault(COUNTRY[m[1]], m.start())
    def made(n, k, lat, lon): return {"name": n, "country": C[k]["n"] if k in C else "", "lat": lat, "lon": lon, "id": C[k]["id"] if k in C else "", "big": C[k]["big"] if k in C else 1500}
    best = None
    spots = [(text.find(l), l) for l in links] + [(m.start(), m[1]) for m in R_LOUD.finditer(text)]
    for at, l in sorted((a, l) for a, l in spots if a >= 0):
        n = l.split(",")[0].strip(); c = CITY.get(l) or CITY.get(n)
        if not c or n in NOT or n in COUNTRY and n in C.get(c[1], {}).get("names", ()): continue
        if l not in LOUD and c[1] and c[1] not in seen: continue           # Paris, Texas
        if not best: best = made(c[0], c[1], c[2], c[3])
    if best: return best
    if seen:
        k = min(seen, key=seen.get); c = C[k]; return made(c["n"], k, *c["at"])
