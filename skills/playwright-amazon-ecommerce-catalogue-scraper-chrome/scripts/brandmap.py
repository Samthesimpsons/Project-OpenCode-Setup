"""Usage: brandmap.py <build output> <run.json> [brands.txt]. Maps brand_review names that start with a brand in the brand list
(default ../brands.txt; one brand per line, aliases after |, the first name is the brand). Writes meta.brand_fixes and prints the rest."""
import json, re, sys, unicodedata, pathlib
fold = lambda s: re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", re.sub(r"['‘’`´]", "", str(s or ""))).encode("ascii", "ignore").decode().lower()).strip()
pairs = []
for line in pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else pathlib.Path(__file__).resolve().parent.parent / "brands.txt").read_text(encoding="utf-8").splitlines():
    names = [x.strip() for x in line.split("|") if x.strip()]
    pairs += [(fold(a), names[0]) for a in names]
pairs.sort(key=lambda p: -len(p[0]))
t = open(sys.argv[1]).read(); review = json.loads(t[t.find("{"):])["brand_review"]
run = json.load(open(sys.argv[2])); fixes = run["meta"].setdefault("brand_fixes", {}); left = []
for x in review:
    n = " " + fold(x["name"]) + " "
    hit = next((b for a, b in pairs if n.startswith(" " + a + " ")), None)
    if hit: fixes[x["product_id"]] = hit
    else: left.append(x)
json.dump(run, open(sys.argv[2], "w"), ensure_ascii=False)
print(f"{len(review) - len(left)} mapped from brands.txt, {len(left)} left")
for x in left: print(x["product_id"], "|", x["name"][:85], "|", x.get("suggestion"))
