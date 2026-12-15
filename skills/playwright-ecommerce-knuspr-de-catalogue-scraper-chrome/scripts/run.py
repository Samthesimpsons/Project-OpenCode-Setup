#!/usr/bin/env python3
"""run.py <work folder>            the search results of every keyword (simple scrape)
run.py <work folder> details    the product pages of the brands in detail-brands.txt (detail scrape, after finish.py)

It reads every keyword of keywords.txt on knuspr.de, in the tab of the playwright-cli session knu1.
Knuspr changes the order and some products at each load, so it reads each keyword READS times. It saves one file per keyword
(kw-<n>.json) and skips keywords that have a file. Thus it is safe to run again after a stop: at most one keyword is lost.
A Cloudflare pass ends after 30 minutes. The next request then gets HTTP 403, and the script opens the results page once, so that the
browser does its check. The script never solves a check: it stops when the store page does not open by itself, and when a second 403
comes within 25 minutes, because then the pace is the cause.
The details go to detail.json, which is saved after each product, so a second start reads only the products that are left."""
import json, os, random, re, subprocess, sys, tempfile, time, unicodedata, urllib.parse
SESSION, READS, PAUSE, DETAIL_PAUSE = "knu1", 12, (10, 18), (20, 40)   # seconds between two reads, and between two product pages
HERE = os.path.dirname(os.path.abspath(__file__))
PW_RUN = os.path.expanduser("~/.config/opencode/skills/playwright-amazon-ecommerce-catalogue-scraper-chrome/scripts/pw-run.sh")
TMP = tempfile.mkdtemp(prefix="knu-")                              # playwright-cli writes its .playwright-cli folder into the current folder

def sh(*cmd):
    r = subprocess.run(cmd, cwd=TMP, capture_output=True, text=True, timeout=180)
    if r.returncode or r.stdout.startswith("### Error"): raise RuntimeError((r.stdout + r.stderr).strip()[:400].replace("\n", " "))
    return r.stdout
def ev(js): return json.loads(sh("playwright-cli", "-s=" + SESSION, "--raw", "eval", js))
def keywords(folder): return list(dict.fromkeys(x.strip() for x in open(folder + "/keywords.txt", encoding="utf-8") if x.strip()))
def target(folder, i): return f"{folder}/kw-{i:02d}.json"
def search_url(kw): return "https://www.knuspr.de/suche?" + urllib.parse.urlencode({"q": kw, "companyId": 1})
def open_page(url):
    sh("playwright-cli", "-s=" + SESSION, "goto", url)
    for _ in range(6):
        time.sleep(5)
        if ev("!!document.querySelector('[data-test=delivery-times]')"): break
    else: raise RuntimeError("the store page did not open. Look at the Knuspr tab: a human check is for the user.")
    for f in ("knuspr-reader.js", "knuspr-product.js"): sh(PW_RUN, SESSION, f"{HERE}/{f}")
renewed = 0
def read(js, url):                                                 # one read. When the Cloudflare pass has ended, open the page once and read again.
    global renewed
    try: return json.loads(ev(js))
    except RuntimeError as e:
        if "BLOCKED: HTTP 403" not in str(e) or time.time() - renewed < 25 * 60: raise
        print(time.strftime("%T"), "the Cloudflare pass ended, the browser does its check again", flush=True)
        time.sleep(random.uniform(*PAUSE)); open_page(url); renewed = time.time(); time.sleep(random.uniform(*PAUSE)); return json.loads(ev(js))
def save(data, f): json.dump(data, open(f + ".new", "w", encoding="utf-8"), ensure_ascii=False); os.replace(f + ".new", f)

def fold(s): return " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()).split())
def wanted(folder):                                                # {brand of detail-brands.txt: [products]}; "Name|alias|alias" in the file. The brand field decides, the name only when it is empty.
    run, one = json.load(open(folder + "/run-final.json", encoding="utf-8")), {}
    for h in run["hits"]: one.setdefault(h["product_id"], h)
    out = {}
    for line in open(folder + "/detail-brands.txt", encoding="utf-8"):
        names = [x.strip() for x in line.split("|") if x.strip()]
        if names: out[names[0]] = [h for h in one.values() if any(fold(h["brand"]) == fold(n) or (not h["brand"] and (fold(h["name"]) + " ").startswith(fold(n) + " ")) for n in names)]
    return out
def details(folder):
    f = folder + "/detail.json"; done = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    todo = [h for hs in wanted(folder).values() for h in hs]; left = [h for h in todo if h["product_id"] not in done]; t0 = time.time()
    if left: open_page(left[0]["url"])
    for i, h in enumerate(left, 1):
        done[h["product_id"]] = r = read(f"readProduct({json.dumps(h['product_id'])}, {json.dumps(h['url'])}).then(r => JSON.stringify(r))", h["url"]); save(done, f)
        print(time.strftime("%T"), f"{len(done)}/{len(todo)} {h['name']}" + (f": page not available (HTTP {r['gone']})" if r.get("gone") else ""), flush=True)
        if i < len(left): time.sleep(random.uniform(*DETAIL_PAUSE))
    print(f"COMPLETE: {len(todo)} product pages, {len(left)} of them read now in {(time.time() - t0) / 60:.0f} minutes", flush=True)

def main(folder):
    kws, t0 = keywords(folder), time.time()
    for i, kw in enumerate(kws, 1):
        f = target(folder, i)
        if os.path.exists(f):
            if json.load(open(f, encoding="utf-8"))["keyword"] != kw: sys.exit(f"{f} belongs to another keyword. Use a new work folder for a new keyword list.")
            print(f"{i}/{len(kws)} {kw}: already done", flush=True); continue
        reads = []; open_page(search_url(kw))
        while len(reads) < READS:
            reads.append(read(f"readKeyword({json.dumps(kw)}).then(r => JSON.stringify(r))", search_url(kw)))
            time.sleep(random.uniform(*PAUSE))
        save({"keyword": kw, "reads": reads}, f)
        sizes = sorted({len(r["hits"]) for r in reads}); every = len({h["product_id"] for r in reads for h in r["hits"]})
        print(time.strftime("%T"), f"{i}/{len(kws)} {kw}: {'-'.join(map(str, [sizes[0], sizes[-1]] if len(sizes) > 1 else sizes))} products per read, {every} different in {READS} reads", flush=True)
    print(f"COMPLETE: {len(kws)} keywords in {(time.time() - t0) / 60:.0f} minutes", flush=True)

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["details"]): sys.exit(__doc__)
    try: (details if sys.argv[2:] else main)(os.path.abspath(sys.argv[1]))
    except RuntimeError as e: sys.exit(f"{time.strftime('%T')} STOPPED: {e}")
