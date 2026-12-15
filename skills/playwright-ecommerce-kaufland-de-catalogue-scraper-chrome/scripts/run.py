#!/usr/bin/env python3
"""Run a Kaufland.de listing in the Chrome tab of the playwright-cli session kfl1.
  run.py prescan <work folder>   result count and pages for every keyword (page 1 only)
  run.py start   <work folder>   start the listing job for the keywords that are not complete yet
  run.py plan    <work folder>   products for each brand in detail-brands.txt, brands with no product, and the time (needs no browser)
  run.py details <work folder>   read the product pages of the brands in detail-brands.txt, for the ids in run-final.json (finish.py writes it)
  run.py watch   <work folder>   print the status and save a checkpoint every 5 minutes until the job ends
  run.py status  <work folder>   progress, end time, failures and the last checkpoint (changes nothing)
The work folder holds keywords.txt (one keyword per line). Each start writes its own checkpoint part-<n>.json, so a closed tab or
a blocked job loses at most 5 minutes: run start again. A keyword is complete when a part has it in "queries".
details works in the same way with detail-<n>.json. A product is complete when a detail file has it in "products".
A page with HTTP 404 can come back later, so the next details run reads it once more. After two 404 answers it counts as not available."""
import collections, datetime, glob, json, os, re, subprocess, sys, tempfile, time, unicodedata
SESSION, DELAY_MS, LIMIT, DETAIL_DELAY_MS = "kfl1", 30000, 300, 60000
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.expanduser("~/.config/opencode/skills/playwright-amazon-ecommerce-catalogue-scraper-chrome/scripts")
TMP = tempfile.mkdtemp(prefix="kfl-")                              # playwright-cli writes its .playwright-cli folder into the current folder

def sh(*cmd):
    r = subprocess.run(cmd, cwd=TMP, capture_output=True, text=True, timeout=180)
    if r.returncode or r.stdout.startswith("### Error"): raise RuntimeError((r.stdout + r.stderr).strip()[:500])
    return r.stdout
def ev(js):
    v = json.loads(sh("playwright-cli", "-s=" + SESSION, "--raw", "eval", js)); return v
def page_js(text):
    f = os.path.join(TMP, "snippet.js"); open(f, "w", encoding="utf-8").write(text); return json.loads(sh(ENGINE + "/pw-run.sh", SESSION, f))
def keywords(folder): return list(dict.fromkeys(x.strip() for x in open(folder + "/keywords.txt", encoding="utf-8") if x.strip()))
def parts(folder, kind="part"): return sorted(glob.glob(f"{folder}/{kind}-*.json"), key=lambda p: int(re.search(r"-(\d+)\.json", p)[1]))
def complete(folder): return {q["keyword"] for p in parts(folder) for q in json.load(open(p, encoding="utf-8"))["queries"]}
def fold(s): return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()).strip()
def wanted(folder):                                                # products of the brands in detail-brands.txt. The manufacturer decides only when a product has no brand.
    brands = {fold(x) for x in open(folder + "/detail-brands.txt", encoding="utf-8") if x.strip()}; ids = {}
    for h in json.load(open(folder + "/run-final.json", encoding="utf-8"))["hits"]:
        if fold(h.get("brand") or h.get("manufacturer")) in brands: ids.setdefault(h["product_id"], h["url"])
    return ids
def details(folder):                                               # (records, {product whose page gave HTTP 404: number of runs with that answer})
    read, gone = {}, collections.Counter()
    for p in parts(folder, "detail"):
        r = json.load(open(p, encoding="utf-8")); read.update(r["products"]); gone.update({u.rstrip("/").split("/")[-1] for u, why in r["failures"] if "404" in why})
    return read, {k: v for k, v in gone.items() if k not in read}
def todo_details(folder): read, gone = details(folder); return {i: u for i, u in wanted(folder).items() if i not in read and gone.get(i, 0) < 2}
def hours(pages): m = pages * (DETAIL_DELAY_MS / 1000 + 7) / 60; return f"about {m / 60:.1f} hours" if m >= 60 else f"about {m:.0f} minutes"
def open_page(kw):                                                 # open a results page as a shopper does, then load the helpers (a page change clears them)
    url = "https://www.kaufland.de/s/?search_value=" + __import__("urllib.parse", fromlist=["quote"]).quote(kw)
    sh("playwright-cli", "-s=" + SESSION, "goto", url); time.sleep(7)
    for f in (ENGINE + "/ecx.js", HERE + "/kaufland-reader.js"): sh(ENGINE + "/pw-run.sh", SESSION, f)
def export(target):                                                # the page state, checked with its hash, replaces the checkpoint in one step
    d = tempfile.mkdtemp(dir=TMP); p = ev("ECX.pack()"); files = []
    for i in range(p["slices"]):
        files.append(f"{d}/slice{i}.txt"); open(files[-1], "w").write(sh("playwright-cli", "-s=" + SESSION, "--raw", "eval", f"ECX.slice({i})"))
    subprocess.run(["python3", ENGINE + "/assemble.py", p["sha256"], *files], cwd=d, check=True, capture_output=True)
    subprocess.run(["cp", d + "/run.json", target + ".new"], check=True); os.replace(target + ".new", target)

def prescan(folder):
    kws = keywords(folder); open_page(kws[0])
    for i, k in enumerate(kws):
        if i: time.sleep(20)
        r = page_js(f"(async () => {{ const r = await listPage({{ url: kfUrl({json.dumps(k)}) }}, 1); return JSON.stringify({{ total: r.total, pages: r.pages, ads: r.tiles.filter(t => t.placement === 'Sponsored').length, suggestion: r.suggestion, first: r.tiles.slice(0, 3).map(t => t.name.slice(0, 45)) }}); }})()")
        print(k, "|", r, flush=True)
def start(folder):
    todo = [k for k in keywords(folder) if k not in complete(folder)]
    if not todo: return print("all keywords are complete")
    try: running = ev("!!(window.ECX && ECX.job && ECX.job.running)")
    except RuntimeError: running = False
    if running: sys.exit("a job is already running in the tab")
    open_page(todo[0]); n = len(parts(folder)) + 1; target = f"{folder}/part-{n}.json"
    page_js(f"ECX.state.meta.started = {json.dumps(datetime.datetime.now().isoformat(timespec='minutes'))}; ECX.state.meta.file = {json.dumps(os.path.basename(target))}; "
            f"ECX.collect({json.dumps(todo)}.map(k => ({{ keyword: k, url: kfUrl(k) }})), listPage, {{ delayMs: {DELAY_MS}, limit: {LIMIT} }})")
    time.sleep(5); export(target); print(f"started {len(todo)} keyword(s), checkpoint {target}:", ", ".join(todo))
def start_details(folder):
    todo = todo_details(folder); read, gone = details(folder)
    if not todo: return print(f"all product pages are complete: {len(read)} read, {len(gone)} not available")
    try: running = ev("!!(window.ECX && ECX.job && ECX.job.running)")
    except RuntimeError: running = False
    if running: sys.exit("a job is already running in the tab")
    open_page(keywords(folder)[0]); sh(ENGINE + "/pw-run.sh", SESSION, HERE + "/kaufland-product.js"); target = f"{folder}/detail-{len(parts(folder, 'detail')) + 1}.json"
    page_js(f"ECX.state.meta.started = {json.dumps(datetime.datetime.now().isoformat(timespec='minutes'))}; ECX.state.meta.file = {json.dumps(os.path.basename(target))}; "
            f"ECX.state.hits = {json.dumps([dict(product_id=i, url=u) for i, u in todo.items()])}; ECX.products(readProduct, {{ concurrency: 1, delayMs: {DETAIL_DELAY_MS} }})")
    time.sleep(12); export(target); print(f"started {len(todo)} product pages, checkpoint {target}, {hours(len(todo))}")
def plan(folder):
    names = [x.strip() for x in open(folder + "/detail-brands.txt", encoding="utf-8") if x.strip()]; found = collections.Counter()
    for h in {h["product_id"]: h for h in json.load(open(folder + "/run-final.json", encoding="utf-8"))["hits"]}.values(): found[h.get("brand") or h.get("manufacturer") or ""] += 1
    for n in names:
        hit = {b: c for b, c in found.items() if fold(b) == fold(n)}; words = {w for w in fold(n).split() if len(w) > 3}
        near = [f"{b} ({c})" for b, c in found.most_common() if b and (words & set(fold(b).split()) or (fold(n) + " ").startswith(fold(b) + " ") or (fold(b) + " ").startswith(fold(n) + " "))]
        print(f"{n}: {sum(hit.values())}" + ("" if hit else "  <- no product" + (". Similar names in the workbook: " + ", ".join(near[:6]) if near else "")))
    n = len(todo_details(folder)); print(f"{len(wanted(folder))} products, {n} product pages to read, {hours(n)}")
def status(folder):
    pages = bool(parts(folder, "detail")); files = parts(folder, "detail" if pages else "part")
    if not files: return print("no job was started in this folder")
    try: s = ev("ECX.status()"); mine = ev("ECX.state.meta.file") == os.path.basename(files[-1]); s.update(view=ev("document.visibilityState"), failures=ev("ECX.job.failed"))
    except Exception: mine = False
    if not mine: print("no job of this folder is in the browser tab")
    else:
        pace = s["seconds"] / s["done"] if s["done"] >= (10 if pages else 2) else DETAIL_DELAY_MS / 1000 + 7 if pages else 270   # the first items do not give a good average
        end = datetime.datetime.now() + datetime.timedelta(seconds=pace * (s["total"] - s["done"]))
        print(f'{"running" if s["running"] else "ended"}: {s["done"]}/{s["total"]} {"product pages" if pages else "keywords"} in this job' + ("" if pages else f', {s["hits"]} places') + f', about {pace:.0f} s each' + f', window {s["view"]}' + (f', ends at about {end:%H:%M}' if s["running"] else "") + (f', stopped: {s["stopped"]}' if s["stopped"] else ""))
        if s["failures"]: print("failures:", json.dumps(s["failures"], ensure_ascii=False))
    print("last checkpoint:", datetime.datetime.fromtimestamp(os.path.getmtime(files[-1])).strftime("%Y-%m-%d %H:%M"))
    if pages: read, gone = details(folder); want = wanted(folder); print(f"all detail runs: {sum(i in read for i in want)} of {len(want)} product pages read, {len(gone)} gave HTTP 404")
    else: print(f"complete keywords: {len(complete(folder))} of {len(keywords(folder))}")
def watch(folder):
    target = f'{folder}/{ev("ECX.state.meta.file")}'; pages = "/detail-" in target
    while True:
        try: s = ev("ECX.status()"); now = ev("ECX.state.meta.file")
        except Exception as e: return print(time.strftime("%T"), "TAB LOST: run start again.", str(e)[:200].replace("\n", " "), flush=True)
        if now != os.path.basename(target): return print(time.strftime("%T"), "another job owns the tab", flush=True)
        export(target)
        print(time.strftime("%T"), f'{"running" if s["running"] else "ended"}: {s["done"]}/{s["total"]} {"product pages" if pages else "keywords"}, {s["products"] if pages else s["hits"]} {"read" if pages else "places"}, {s["failed"]} failed, stopped: {s["stopped"]}', flush=True)
        if not s["running"]:
            read, gone = details(folder); left = [i for i in wanted(folder) if i not in read and i not in gone] if pages else [k for k in keywords(folder) if k not in complete(folder)]
            again = [i for i in gone if gone[i] < 2] if pages else []
            if not left and again: return print(f"COMPLETE, but {len(again)} page(s) gave HTTP 404. Run details once more: " + ", ".join(again), flush=True)
            return print("COMPLETE" if not left else "NOT COMPLETE: " + ", ".join(left[:20]) + " | " + json.dumps(ev("ECX.job.failed"), ensure_ascii=False), flush=True)
        for _ in range(30):                                        # check every 10 s if the job ended, and save at the latest after 5 minutes
            time.sleep(10)
            try:
                if not ev("ECX.job.running"): break
            except Exception: break

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("prescan", "start", "plan", "details", "watch", "status"): sys.exit(__doc__)
    {"prescan": prescan, "start": start, "plan": plan, "details": start_details, "watch": watch, "status": status}[sys.argv[1]](os.path.abspath(sys.argv[2]))
