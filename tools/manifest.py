"""Lists every file the streaming PC needs, with its fingerprint. The TPN Control Center reads it to keep TPN News up to date. Run by npm run build."""
import hashlib, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = {}
for top in ("newsroom", "studio"):
    for d, sub, files in os.walk(os.path.join(ROOT, top)):
        sub[:] = sorted(x for x in sub if x not in ("src", "demo", "__pycache__"))
        for f in sorted(files):
            p = os.path.join(d, f)
            if not f.endswith((".md", ".pyc")): out[os.path.relpath(p, ROOT).replace(os.sep, "/")] = hashlib.sha1(open(p, "rb").read()).hexdigest()
out["settings.json"] = hashlib.sha1(open(os.path.join(ROOT, "settings.json"), "rb").read()).hexdigest()
with open(os.path.join(ROOT, "files.json"), "w", newline="\n") as f: json.dump(out, f, indent=0)
print(len(out), "files")
