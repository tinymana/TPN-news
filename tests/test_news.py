import datetime, json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.environ["TPN_NEWS_HOME"] = "/tmp/tpn-news-test"
from zoneinfo import ZoneInfo
from newsroom import gather as G, rundown as R, settings, traffic as T, writer as W
F = os.path.join(ROOT, "tests", "samples"); read = lambda n: open(os.path.join(F, n), encoding="utf-8").read()
S = {**settings.DEFAULT, "writer": "plain"}; DAY = datetime.date(2026, 12, 16); NOW = datetime.datetime(2026, 12, 17, 5, 20, tzinfo=G.UTC); WIKI = read("2026-12-16.wiki")


class News(unittest.TestCase):
    def setUp(s): G.page = lambda d, m: (WIKI, WIKI) if d == DAY else ("", ""); G.feed = lambda *a: []
    def show(s):
        st, _ = G.stories(S, NOW); reps = [T.report("london", read("tfl.json"), False), T.report("hongkong", read("hk.xml"), False)]
        for r in reps: r["at"] = NOW.timestamp()
        return st, R.build(S, st, {x["id"]: W.plain(x) for x in st}, reps, [{"year": 1903, "text": "A thing was opened."}], (), NOW.astimezone(ZoneInfo(S["zone"])))
    def test_every_story_has_a_source_and_place(s):
        st, _ = s.show(); s.assertEqual(len(st), 13); s.assertTrue(all(x["sources"] and x["sources"][0]["url"].startswith("http") and x["place"] for x in st))
    def test_places(s):
        w = {x["id"]: x["where"] for x in s.show()[0]}.values(); s.assertIn("Al Rayyan, Qatar", w); s.assertIn("Strait of Hormuz", w); s.assertNotIn("Paris, France", w); s.assertIn("Dominica", w)
    def test_a_fresh_edit_waits(s):
        G.page = lambda d, m: (WIKI.replace("*Rescuers", "*Aliens land in [[London]] and open a very good sandwich shop. [https://x.example/a (AP)]\n*Rescuers"), WIKI) if d == DAY else ("", "")
        s.assertFalse([x for x in G.stories(S, NOW)[0] if "Aliens" in x["text"]])
    def test_no_source_no_story(s): s.assertEqual(G.parse("'''X'''\n*" + "Something enormous happened somewhere in the world today. " * 3, DAY), [])
    def test_jokes_stay_off_sad_stories(s):
        st, sh = s.show(); sad = {x["id"] for x in st if x["grave"]}
        for a, b in zip(sh, sh[1:]):
            if b["kind"] in ("light", "toss"): s.assertNotIn(a.get("story"), sad, b["id"])
        s.assertTrue(all(l["mood"] == "grave" for x in sh if x.get("story") in sad for l in x["lines"] if l.get("shot") != "wide"))
    def test_said_aloud(s):
        s.assertEqual(W.say("The £180 fee"), "The 180 pounds fee"); s.assertEqual(W.say("won 2–0"), "won 2 to 0"); s.assertEqual(W.say("$3.5 billion deal"), "3.5 billion dollars deal")
    def test_claude_stays_cheap(s):
        """A PC set up when the limit was $2 still gets the 25 cent one, and nothing is sent once it's spent."""
        import tempfile
        root, ask, spent = settings.ROOT, W.urllib.request.urlopen, W.spent
        try:
            settings.ROOT = tempfile.mkdtemp()
            with open(os.path.join(settings.ROOT, "settings.json"), "w") as f: json.dump({"daily_usd": 2, "stories": 12}, f)
            S = settings.load(); s.assertEqual((S["claude_daily_usd"], S["stories"], W.WRITER, W.CHECKER), (.25, 12, "claude-haiku-5-5", "claude-haiku-5-5"))
            W.spent = lambda add=0.: .2499; W.urllib.request.urlopen = lambda *a, **k: s.fail("it asked Claude after the money ran out")
            with s.assertRaises(W.Broke): W.ask(S, W.WRITER, "x", "y", {}, 6000)
        finally: settings.ROOT, W.urllib.request.urlopen, W.spent = root, ask, spent
    def test_invented_facts_are_caught(s):
        src = "Four tankers hit mines in the Strait of Hormuz. Reported by: Al Jazeera"; s.assertEqual(W.facts_hold("Four tankers hit mines, Al Jazeera reports.", src), [])
        s.assertTrue(W.facts_hold("Nine tankers hit mines.", src)); s.assertTrue(W.facts_hold("Tankers hit mines, said Admiral Smith.", src))
    def test_headlines_are_whole(s):
        for x in s.show()[0]: s.assertLessEqual(len(x["headline"]), 118); s.assertNotRegex(x["headline"], r"\b(the|of|in|and|to|with|a)$")
    def test_highways(s):
        now = datetime.datetime.now(ZoneInfo("America/Los_Angeles")); log = lambda t, l, at="34073000:118360000": f'<Log ID="1"><LogTime>"{now.strftime("%b %d %Y %I:%M%p")}"</LogTime><LogType>"{t}"</LogType><Location>"{l}"</Location><LATLON>"{at}"</LATLON></Log>'
        r = T.la("<State>" + log("1182-Trfc Collision-No Inj", "I405 N / Sunset Blvd Ofr") + log("1144-Fatality", "Us101 S / Vine St") + log("1125-Traffic Hazard", "I80 E / X St", "38000000:121000000") + log("CFS", "I10 W / La Brea Ave") + "</State>")
        s.assertEqual([(i["road"], i["near"], i["light"]) for i in r], [("the 405 northbound", "Sunset Boulevard", True), ("the 101 southbound", "Vine Street", False)])
    def test_dash_never_jokes_about_a_crash(s):
        rep = {"city": "la", "name": "Los Angeles", "zone": "America/Los_Angeles", "credit": "", "at": NOW.timestamp(), "cams": [], "incidents": [{"id": "1", "what": "a serious crash", "road": "the 5", "way": "", "near": "", "light": False, "color": "red"}]}
        s.assertFalse([l for l in W.dash(S, [rep], NOW, "t") if l["text"] in W.D_JOKE])


if __name__ == "__main__": unittest.main()
