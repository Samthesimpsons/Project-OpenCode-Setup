#!/usr/bin/env python3
"""Run an amazon.de scrape in the Chrome tab of the playwright-cli session amd1.
  run.py setup                          set German, EUR and the postal code, and check them
  run.py prescan <work folder>          result count, pages and sample names for every keyword (page 1 only)
  run.py start   <work folder> [limit]  start the listing job for the keywords that are not complete (limit = places per keyword. Default: the limit of the earlier start, or 300)
  run.py brands  <work folder>          products of each brand in detail-brands.txt, and the time to read their pages
  run.py details <work folder>          read the product pages of these brands
  run.py watch   <work folder>          print the status and save a checkpoint every 5 minutes until the job ends
The work folder holds
  keywords.txt       one keyword per line. "Basis für Ramen | grocery" searches in one department (the value of i= in the Amazon URL).
  detail-brands.txt  one brand per line, with aliases: "Arche Naturküche|Arche". Needed for brands and details only.
  brand-fixes.txt    optional, "ASIN=Brand" lines for names that the brand list reads wrong.
Each start writes its own checkpoint part-<n>.json (details: detail-<n>.json), so a closed tab or a blocked job loses at most 5 minutes: run the
command again. A keyword is complete when a part has it with the same search URL, so a changed department reads only that keyword again."""
import collections, datetime, glob, json, os, re, subprocess, sys, tempfile, time, unicodedata, urllib.parse
SESSION, ZIP, LIMIT, DELAY_MS, DETAIL_DELAY_MS, DETAIL_SECONDS = "amd1", "10115", 300, 30000, 60000, 62
HERE = os.path.dirname(os.path.abspath(__file__)); ENGINE = os.path.join(HERE, "..", "scripts")
TMP = tempfile.mkdtemp(prefix="amd-")                              # playwright-cli writes its .playwright-cli folder into the current folder

# --- browser
def sh(*cmd):
    r = subprocess.run(cmd, cwd=TMP, capture_output=True, text=True, timeout=180)
    if r.returncode or r.stdout.startswith("### Error"): raise RuntimeError((r.stdout + r.stderr).strip()[:500])
    return r.stdout
def pw(*args): return sh("playwright-cli", "-s=" + SESSION, *args)
def ev(js): return json.loads(pw("--raw", "eval", js))
def page_js(text):
    f = os.path.join(TMP, "snippet.js"); open(f, "w", encoding="utf-8").write(text); return json.loads(sh(ENGINE + "/pw-run.sh", SESSION, f))
def go(url, wait=7): pw("goto", url); time.sleep(wait)
def open_page(url):                                                # open a results page as a shopper does, then load the helpers (a page change clears them)
    go(url)
    for f in (ENGINE + "/ecx.js", HERE + "/amazon-de-readers.js"): sh(ENGINE + "/pw-run.sh", SESSION, f)
    page_js(f"window.DE_ZIP = {json.dumps(ZIP)}; checkSession(document); 'session ok'")
def busy():
    try: return ev("!!(window.ECX && ECX.job && ECX.job.running)")
    except RuntimeError: return False
def export(target):                                                # the page state, checked with its hash, replaces the checkpoint in one step
    d = tempfile.mkdtemp(dir=TMP); p = ev("ECX.pack()"); files = []
    for i in range(p["slices"]):
        files.append(f"{d}/slice{i}.txt"); open(files[-1], "w").write(pw("--raw", "eval", f"ECX.slice({i})"))
    subprocess.run(["python3", ENGINE + "/assemble.py", p["sha256"], *files], cwd=d, check=True, capture_output=True)
    subprocess.run(["cp", d + "/run.json", target + ".new"], check=True); os.replace(target + ".new", target)

# --- work folder
def lines(path): return [x.strip() for x in open(path, encoding="utf-8") if x.strip() and x[0] != "#"]
def plan(folder):                                                  # [{keyword, dept, url}] in the order of keywords.txt
    out = {}
    for l in lines(folder + "/keywords.txt"):
        k, _, dept = (x.strip() for x in l.partition("|")); q = lambda s: urllib.parse.quote(s, safe="!~*'()")
        out.setdefault(k, {"keyword": k, "dept": dept, "url": f"https://www.amazon.de/s?k={q(k)}" + (f"&i={q(dept)}" if dept else "") + "&__mk_de_DE=" + q("ÅMÅŽÕÑ")})
    return list(out.values())
def parts(folder, kind="part"): return sorted(glob.glob(f"{folder}/{kind}-*.json"), key=lambda p: int(re.search(r"-(\d+)\.json", p)[1]))
def load(path): return json.load(open(path, encoding="utf-8"))
def listing(folder):                                               # {keyword: (query, tiles, part)} for the complete keywords. The newest read wins.
    out = {}; url = {q["keyword"]: q["url"] for q in plan(folder)}
    for p in parts(folder):
        r = load(p)
        for q in r["queries"]:
            if url.get(q["keyword"]) == q["url"]: out[q["keyword"]] = (q, sorted((h for h in r["hits"] if h["keyword"] == q["keyword"]), key=lambda h: h["position"]), r)
    return out
def left(folder): done = listing(folder); return [q for q in plan(folder) if q["keyword"] not in done]

# --- brands: the earliest listed brand in the product name. "^" = only at the start of the name. "~" = reseller, only when the name has no other brand.
def fold(s):                                                       # the same rule as fold() in build_workbook.py
    s = unicodedata.normalize("NFKD", re.sub(r"['‘’`´]", "", str(s or ""))).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()
def wish(folder): p = folder + "/detail-brands.txt"; return [[n.strip() for n in l.split("|")] for l in lines(p)] if os.path.exists(p) else []
def brands(folder):                                                # {product_id: brand} for the names that show a brand
    show = {fold(n): w[0] for w in wish(folder) for n in w}; pairs = [(fold(n), False, False, w[0]) for w in wish(folder) for n in w]
    for l in lines(HERE + "/brands.txt"):
        names = l.lstrip("~").split("|"); disp = names[0].lstrip("^").strip(); disp = show.get(fold(disp), disp)
        pairs += [(fold(a), a.startswith("^"), l[0] == "~", disp) for a in names]
    strict = {a for a, start, *_ in pairs if start}; pairs = [(a, start or a in strict, res, disp) for a, start, res, disp in pairs if a]   # a common word stays "start of the name" only
    out = {}
    for _, hits, _ in listing(folder).values():
        for h in hits:
            n = f" {fold(h['name'])} "; found = [(res, n.find(f" {a} "), -len(a), disp) for a, start, res, disp in pairs if f" {a} " in n and (not start or n.startswith(f" {a} "))]
            if found: out.setdefault(str(h["product_id"]), min(found)[3])
    f = folder + "/brand-fixes.txt"
    if os.path.exists(f): out.update(tuple(x.strip() for x in l.split("=", 1)) for l in lines(f))
    return out
def wanted(folder):                                                # {product_id: brand} of the brands in detail-brands.txt: brand order first, then best place
    order = [w[0] for w in wish(folder)]; br = brands(folder); best = {}
    for _, hits, _ in listing(folder).values():
        for h in hits: p = str(h["product_id"]); best[p] = min(best.get(p, 9999), h["position"])
    return {p: br[p] for p in sorted((p for p in best if br.get(p) in order), key=lambda p: (order.index(br[p]), best[p]))}
def details(folder):                                               # (product records, {product_id: reason} for pages that do not exist)
    read, gone = {}, {}
    for p in parts(folder, "detail"):
        r = load(p); read.update(r["products"]); gone.update({u.split("/")[-1]: why for u, why in r["failures"] if "404" in why})
    return read, {k: v for k, v in gone.items() if k not in read}

# --- commands
STATE = """JSON.stringify({ store: !!document.querySelector('#twotabsearchtextbox'), title: document.title.slice(0, 60), location: ((document.querySelector('#glow-ingress-line2') || {}).innerText || '').replace(/\\u200c/g, '').trim(),
  language: document.documentElement.lang, currency: (document.cookie.match(/i18n-prefs=([^;]+)/) || [])[1] || '', consent: !!document.querySelector('#sp-cc') })"""
def setup():
    state = lambda: json.loads(v) if isinstance(v := ev(STATE), str) else v
    go("https://www.amazon.de/"); s = state()
    if not s["store"]: sys.exit(f'The store is not open ("{s["title"]}"). Ask the user to look at the Scraper window and to click "Weiter shoppen" or pass the check. Then run setup again.')
    if s["consent"]: sys.exit('A cookie dialog is open. Click "Ablehnen" (reject) in the page. Then run setup again.')
    if not s["language"].lower().startswith("de") or s["currency"] != "EUR":
        go("https://www.amazon.de/customer-preferences/edit"); pw("click", "getByRole('radio', { name: /^Deutsch/ })"); time.sleep(2)
        if ev("(document.querySelector('#icp-currency-dropdown') || { value: 'EUR' }).value") != "EUR": pw("select", "#icp-currency-dropdown", "EUR")
        pw("click", "getByRole('button', { name: /Save changes|Änderungen speichern/i })"); time.sleep(8); s = state()
    if ZIP not in s["location"]:
        pw("click", "#nav-global-location-popover-link"); time.sleep(4)
        if ev("!!(document.querySelector('#GLUXChangePostalCodeLink') || {}).offsetParent"): pw("click", "#GLUXChangePostalCodeLink"); time.sleep(2)   # another postal code is set: the input is hidden
        pw("fill", "#GLUXZipUpdateInput", ZIP); time.sleep(1); pw("click", "#GLUXZipUpdate"); time.sleep(5)
        go("https://www.amazon.de/"); s = state()
    ok = s["language"].lower().startswith("de") and s["currency"] == "EUR" and ZIP in s["location"]; print("session ok:" if ok else "NOT CORRECT:", s); sys.exit(0 if ok else 1)
def prescan(folder):
    todo = plan(folder); open_page(todo[0]["url"])
    for i, q in enumerate(todo):
        if i: time.sleep(20)
        r = page_js(f"(async () => {{ const r = await listPage({{ url: {json.dumps(q['url'])} }}, 1), t = r.tiles; return JSON.stringify({{ total: r.total, pages: r.pages, places: t.length, ads: t.filter(x => x.placement === 'Sponsored').length, names: t.filter((x, i) => x.placement === 'Organic' && i % 9 === 4).map(x => x.name.slice(0, 45)) }}); }})()")
        r = json.loads(r) if isinstance(r, str) else r; print(q["keyword"], f'[{q["dept"]}]' if q["dept"] else "", "|", r, flush=True)
def begin(folder, kind, count, js):
    target = f"{folder}/{kind}-{len(parts(folder, kind)) + 1}.json"
    page_js(f"ECX.state.meta.started = {json.dumps(datetime.datetime.now().isoformat(timespec='minutes'))}; ECX.state.meta.file = {json.dumps(os.path.basename(target))}; {js}")
    time.sleep(12); export(target); print(f"started {count}, checkpoint {target}")
def start(folder, limit=None):
    todo = left(folder); limit = limit or max([load(p)["meta"].get("limit", LIMIT) for p in parts(folder)], default=LIMIT)
    if not todo: return print("all keywords are complete")
    open_page(todo[0]["url"])
    begin(folder, "part", f"{len(todo)} keyword(s), top {limit}", f"ECX.state.meta.limit = {limit}; ECX.collect({json.dumps([dict(keyword=q['keyword'], url=q['url']) for q in todo])}, listPage, {{ delayMs: {DELAY_MS}, limit: {limit} }})")
def show_brands(folder):
    want = wanted(folder); read, gone = details(folder); c = collections.Counter(want.values()); todo = [p for p in want if p not in read and p not in gone]
    for w in wish(folder): print(f"{c[w[0]]:5}  {w[0]}")
    print(f"{len(want)} products, {len(todo)} pages to read, about {len(todo) * DETAIL_SECONDS / 3600:.1f} hours"); print("no product:", ", ".join(w[0] for w in wish(folder) if not c[w[0]]) or "none")
def start_details(folder):
    if left(folder): sys.exit("the listing is not complete: " + ", ".join(q["keyword"] for q in left(folder)))
    read, gone = details(folder); todo = [p for p in wanted(folder) if p not in read and p not in gone]
    if not todo: return print(f"all product pages are complete: {len(read)} read, {len(gone)} not available")
    open_page(plan(folder)[0]["url"]); hits = [dict(product_id=p, url="https://www.amazon.de/dp/" + p) for p in todo]
    begin(folder, "detail", f"{len(todo)} product pages, about {len(todo) * DETAIL_SECONDS / 3600:.1f} hours", f"ECX.state.hits = {json.dumps(hits)}; ECX.products(readDetail, {{ concurrency: 1, delayMs: {DETAIL_DELAY_MS} }})")
def watch(folder):
    try: target = f'{folder}/{ev("ECX.state.meta.file")}'; pages = "/detail-" in target
    except RuntimeError as e: sys.exit("TAB LOST: there is no job in the tab. Start again. " + " ".join(str(e).split())[:200])
    while True:
        for again in (True, False):                                # one browser command can fail while the tab is fine, so try twice
            try:
                s = ev("ECX.status()")
                if ev("ECX.state.meta.file") != os.path.basename(target): return print(time.strftime("%T"), "TAB LOST: another job runs in the tab", flush=True)
                export(target); break
            except Exception as e:
                if not again: return print(time.strftime("%T"), "TAB LOST: start again.", " ".join(str(e).split())[:200], flush=True)
                time.sleep(15)
        print(time.strftime("%T"), f'{"running" if s["running"] else "ended"}: {s["done"]}/{s["total"]} {"product pages" if pages else "keywords"}, {s["products"] if pages else s["hits"]} {"read" if pages else "places"}, {s["failed"]} failed, stopped: {s["stopped"]}', flush=True)
        if not s["running"]:
            read, gone = details(folder); rest = [p for p in wanted(folder) if p not in read and p not in gone] if pages else [q["keyword"] for q in left(folder)]
            return print("COMPLETE" if not rest else "NOT COMPLETE: " + ", ".join(rest[:20]) + " | " + json.dumps(ev("ECX.job.failed"), ensure_ascii=False), flush=True)
        for _ in range(30):                                        # check every 10 s if the job ended, and save at the latest after 5 minutes
            time.sleep(10)
            try:
                if not ev("ECX.job.running"): break
            except Exception: break

if __name__ == "__main__":
    a = sys.argv[1:]; C = {"prescan": prescan, "start": start, "brands": show_brands, "details": start_details, "watch": watch}
    try:
        if a and a[0] in ("setup", "prescan", "start", "details") and busy(): sys.exit("A job is running in the tab. These commands change the page, and that ends the job. Wait for the end, or use watch.")
        if a == ["setup"]: setup()
        elif len(a) == 2 and a[0] in C or len(a) == 3 and a[0] == "start" and a[2].isdigit(): C[a[0]](os.path.abspath(a[1]), *map(int, a[2:]))
        else: sys.exit(__doc__)
    except RuntimeError as e: sys.exit(("The session amd1 is not attached. Attach first.\n" if "is not open" in str(e) else "browser error: ") + str(e))
