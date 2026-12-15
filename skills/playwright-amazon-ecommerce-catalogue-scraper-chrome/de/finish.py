#!/usr/bin/env python3
"""finish.py <work folder> <output folder> --label LABEL [--partial] [--note "Label=Text" ...]
Joins the checkpoints of run.py, sets the brands and the notes, builds one workbook for all keywords, lets Windows Excel calculate it, and checks
the saved file against the raw data. With detail-<n>.json files it adds the product-page columns for the products that were read.
It stops when a keyword or a product page is missing. --partial builds what is there. It changes no checkpoint, so it is safe to run again."""
import argparse, collections, datetime, json, os, re, shutil, subprocess, sys, tempfile
import openpyxl, build_workbook as bw
from run import HERE, ZIP, brands, details, left, listing, plan, wanted, wish
DEPARTMENTS = {"grocery": "Lebensmittel & Getränke"}
RAW = ("attrs", "bullets", "description", "nutrition", "aspects", "video_groups", "video_raw", "related_videos", "buybox", "detail", "read_at", "asin_shown")
num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)

def clean_tile(h):
    d = re.sub(r"(?<=[^\s|])\s*(Oder schnellste|Lieferung noch vor)", r" | \1", h.get("delivery") or "")
    h = {**h, "delivery": re.sub(r"\s*\|\s*(\|\s*)*", " | ", d).strip(" |"), "sold_total": None}; h.pop("ships_from", None)
    if not h.get("brand"): h.pop("brand", None)
    for k in ("offer_low", "offer_count"): h[k] = h.get(k) or None
    return h
def clean_page(p, tile_offers):                                    # raw fields of readDetail -> workbook columns
    p = dict(p); a = {}
    for k, v in p["attrs"]: a.setdefault(k.lower(), v)
    topics = lambda good: " | ".join(f"{k} ({pos}+ / {neg}-)" for k, pos, neg in p["aspects"] if (pos >= .7 * (pos + neg)) == good)
    size, named = p.get("size") or "", bw.parse_size(p["name"])[0] or ""; length = re.compile(r"\d\s?[cm]m\b", re.I)   # sellers often enter the dimensions of the box as the size
    box = length.search(size) and (named and not length.search(named) or re.search(r"[x×]\s?\d", size))
    if box or not bw.parse_size(size)[0]: p["size"] = None         # the builder then reads the size from the product name
    p["review_pos"], p["review_neg"] = topics(True), topics(False)
    p["rating_breakdown"] = " | ".join(f"{5 - i}★ {v}%" for i, v in enumerate(p["rating_breakdown"])) if p["rating_breakdown"] else ""
    if p["other_sellers"] is None: p["other_sellers"] = tile_offers or ""
    p["enhanced_type"] = " | ".join(p["enhanced_type"]); p["attr_count"] = len(a)
    p["total_chars"] = p["desc_chars"] + p["enhanced_chars"] + sum(map(len, p["bullets"]))
    r = re.match(r"(Nr\. [\d.]+ in .+?)(?= \(|$| Nr\.)", a.get("amazon bestseller-rang", "")); p["bsr"] = r.group(1) if r else ""
    g = p["video_groups"].get("IB_G1", 0); p["video_types"] = " | ".join(x for x in (g and f"Gallery {g}", p["video_count"] > g and f"Enhanced content {p['video_count'] - g}") if x)
    for k in ("origin", "ingredients", "gtin", "category"): p[k] = p.get(k) or ""
    for k in ("seller", "fulfilment", "ships_from"): p[k] = re.sub(r",?\s*Preise inkl\. MwSt\.?$", "", p.get(k) or "").strip()   # small print after the seller name
    p["page_brand"] = p.pop("brand", None) or ""                   # the Brand column keeps the brand from the name
    return {k: v for k, v in p.items() if k not in RAW}
def local(ts): return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")

def notes(a, hits, pages, gone, br, started, when):
    depts = {q["keyword"]: DEPARTMENTS.get(q["dept"], q["dept"]) for q in plan(a.folder) if q["dept"]}
    out = [["Session", f"amazon.de in German as a guest (not signed in), prices in EUR, delivery to {ZIP}. Windows Chrome, profile Scraper. The listing started on {started} (local time of the computer)." + (f" Product pages were read from {when[0]} to {when[-1]}." if when else "")]]
    if depts: out.append(["Departments", "These keywords were searched in one department only: " + "; ".join(f"{k} ({d})" for k, d in depts.items()) + ". All other keywords use all departments. Thus do not compare their ad share and result count directly."])
    out += [["Result count", "Amazon's count is for 'Ergebnisse oder Vorschläge' (results or suggestions). Amazon can report fewer results than the pages hold, so lower places can be suggestions that are less relevant to the keyword."],
        ["Price", "'None shown' means that there is no featured offer, so Amazon shows no main price. When the result tile shows a lowest offer in place of the price ('Keine hervorgehobenen Angebote verfügbar'), it is in the column 'Lowest offer when no featured offer (site)'. Average prices do not include these offers."],
        ["Original price", "The struck-through price: 'Statt' (earlier price) or 'UVP' (recommended retail price), as Amazon shows it."],
        ["Availability", "Amazon's result tiles show stock only when it is low ('Nur noch 5 auf Lager') or when no featured offer exists. 'None shown' means that Amazon shows no stock message."],
        ["Brand", "Amazon's result tiles have no brand field for most keywords. The brand comes from the product name, with a checked brand list. 'Unbranded' means that the name shows no known brand. Reseller brands (for example Yoaxia or Papa Vo) count only when the name shows no other brand."],
        ["Ads", "Amazon changes the ads, and can move the ad blocks by one place, at each page load."],
        ["Irrelevant results", "Places are kept as Amazon shows them, also when a product does not fit the keyword."]]
    if wish(a.folder): found = {br.get(str(h["product_id"])) for h in hits}; out.append(["Brands not found", "These brands of the request have no product in the results: " + (", ".join(w[0] for w in wish(a.folder) if w[0] not in found) or "none") + "."])
    if pages:
        c = collections.Counter(br[p] for p in pages if p in br); n = len({h["product_id"] for h in hits})
        out += [["Scrape detail", f"'Detailed' rows have their product page read: {len(pages)} products of these brands: " + ", ".join(f"{b} ({k})" for b, k in c.most_common()) + ". 'Simple' rows keep only the search-result data, so their product-page columns are blank."
                 + f" The percentages under 'Coverage' count all {n:,} products, so a product-page column can reach at most {len(pages) / n:.0%}." + (f" {len(gone)} product page(s) do not exist (HTTP 404): {', '.join(gone)}." if gone else "")],
            ["Detailed prices", "On the Products sheet, price, original price, unit price, availability, delivery, promotions and badges of 'Detailed' rows come from the product page, which was read after the search. When the page shows no stock, delivery, promotion, badge or units sold, the row keeps the value of the result tile. The Keyword Hits sheet keeps the values of each result tile."],
            ["Seller and other sellers", "Seller is the seller of the featured offer ('Verkäufer'). 1P = sold by Amazon. Fulfilled by is the 'Versender'. '# other sellers' is the number of offers that Amazon shows in 'Andere Verkäufer bei Amazon' or in place of the price. When no seller has the featured offer, Seller and Price read 'None shown'."],
            ["Reviews (Detailed)", "Review summary is Amazon's AI overview ('Die Kunden sagen'). Praised for and Criticised for list the topics of that overview with the number of positive (+) and negative (-) mentions. A topic with 70% or more positive mentions is in 'Praised for'. Rating breakdown is the share of each star level."],
            ["Brand on product page", "The brand line of the product page, as Amazon shows it. For listings of resellers it often names the reseller and not the maker. The Brand column keeps the brand from the product name."],
            ["Summary columns for content", "Avg # images, % with video, % with enhanced content, % 1P and Avg description use only the 'Detailed' rows."],
            ["Not collected", "For 'Simple' rows: the product-page columns. For all rows: # reviews with text, # Q&A, seller rating and the text of single reviews."]]
    else: out.append(["Not collected", "This is a simple scrape of the search results. Seller, 1P/3P, images, videos, A+ content and review text are on the product pages, which were not opened."])
    return out + [n.split("=", 1) for n in a.note]

def excel(path):                                                   # openpyxl writes formulas with no values. Excel calculates and saves them, so every viewer shows numbers.
    win = lambda p: subprocess.run(["wslpath", "-w", p], capture_output=True, text=True, check=True).stdout.strip()
    try: r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", win(HERE + "/recalc.ps1"), win(path)], capture_output=True, text=True, timeout=180); return (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e: return f"ERROR {e}"
def check(path, run):                                              # problems between the saved workbook and the raw data
    wb = openpyxl.load_workbook(path, data_only=True); bad = []
    table = lambda ws: [dict(zip([c.value for c in ws[1]], r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    bad += [f"{ws.title}!{c.coordinate} {c.value}" for ws in wb for row in ws.iter_rows() for c in row if c.data_type == "e"]
    rows = {r["Keyword / listing"]: r for r in table(wb["Summary"])}; by_kw = collections.defaultdict(list)
    for h in run["hits"]: by_kw[h["keyword"]].append(h)
    for k, hs in by_kw.items():
        p = [h["price"] for h in hs if num(h["price"])]; r = rows[k]; want = (len(hs), sum(h["placement"] == "Sponsored" for h in hs), round(sum(p) / len(p), 2) if p else None)
        got = (r["Tiles collected"], r["Sponsored"], round(r["Avg price (EUR)"], 2) if num(r["Avg price (EUR)"]) else None)
        if got != want: bad.append(f"Summary {k}: {got}, raw data {want}")
    prods = {r["Product ID"]: r for r in table(wb["Products"])}; shown = lambda v: "None shown" if v in ("", None) else v
    for i, p in run["products"].items():
        r = prods[i]; got, want = (r["Price"], r["Seller"], r["# images"], r["Scrape detail"]), (shown(p["price"]), shown(p["seller"]), p["image_count"], "Detailed")
        if tuple(map(str, got)) != tuple(map(str, want)): bad.append(f"Products {i}: {got}, raw data {want}")
    return bad

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("out"); ap.add_argument("--label", required=True); ap.add_argument("--partial", action="store_true"); ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args(); a.folder = os.path.abspath(a.folder); done = listing(a.folder)
    if left(a.folder):
        print("not complete:", ", ".join(q["keyword"] for q in left(a.folder)))
        if not a.partial: sys.exit("Run start again, or use --partial.")
    queries, hits, no_ads = [], [], []
    for q in plan(a.folder):
        if q["keyword"] not in done: continue
        rec, hs, _ = done[q["keyword"]]; hs = [clean_tile(h) for h in hs]; pages = collections.defaultdict(list)
        assert [h["position"] for h in hs] == list(range(1, len(hs) + 1)), f'{q["keyword"]}: positions have gaps'
        for h in hs: pages[h["page"]].append(h["placement"])
        no_ads += [f'{q["keyword"]} page {n}' for n, t in pages.items() if len(t) >= 20 and "Sponsored" not in t]
        total = rec.get("site_total"); again = len(hs) - len({h["product_id"] for h in hs})
        note = (f"Amazon reports {total:,} results. " if total is not None else "Amazon shows no result count. ") + f"{len(hs)} places collected from {max(pages, default=0)} pages; {again} of them show a product again."
        if q["dept"]: note += f' Searched in the department {DEPARTMENTS.get(q["dept"], q["dept"])} only.'
        queries.append({**rec, "note": note}); hits += hs
    read, gone = details(a.folder); want, br, ids = wanted(a.folder), brands(a.folder), {str(h["product_id"]) for h in hits}; missing = [p for p in want if p not in read and p not in gone] if read else []
    if missing and not a.partial: sys.exit(f"{len(missing)} product pages are not read yet. Run details again, or use --partial.")
    offers = {str(h["product_id"]): h["offer_count"] for h in hits if h["offer_count"]}; pages = {p: clean_page(r, offers.get(p)) for p, r in read.items() if p in ids}
    runs = [r for _, _, r in done.values()]; started = min(r["meta"]["started"] for r in runs); limit = max(r["meta"].get("limit", 300) for r in runs); when = sorted(local(read[p]["read_at"]) for p in pages)
    meta = dict(retailer="Amazon", market="DE", site="amazon.de", currency="EUR", collected=started[:10], level=3 if pages else 1, simple_unread=bool(pages), brand_fixes=br, label=a.label,
        add=["unit_price", "promotions", "badges"] + ["gtin"] * bool(pages), drop=["sold_total", "ships_from", "reviews_with_text", "qa_count", "seller_rating", "official_store"],
        scope=f"top {limit} result places per keyword, ads included" + (". Product pages read for the products of the listed brands (Detailed); all other products keep the search-result data (Simple)" if pages else ""),
        extras=[["offer_low", "Lowest offer when no featured offer (site)"], ["offer_count", "# offers when no featured offer (site)"]]
             + [["page_brand", "Brand on product page (site)"], ["bsr", "Bestseller rank (site)"], ["origin", "Country of origin (site)"], ["ingredients", "Ingredients (site)"]] * bool(pages),
        notes=notes(a, hits, pages, gone, br, started.replace("T", " "), when))
    run = {"meta": meta, "queries": queries, "hits": hits, "products": pages, "failures": []}
    json.dump(run, open(a.folder + "/run-final.json", "w", encoding="utf-8"), ensure_ascii=False)
    tmp, info = bw.build(json.loads(json.dumps(run)), tempfile.mkdtemp()); name = os.path.basename(tmp); path = os.path.join(a.out, name); os.makedirs(a.out, exist_ok=True)
    if os.path.exists(os.path.join(a.out, "~$" + name)): sys.exit(f"Excel has {name} open. Ask the user to close it, then run finish.py again.")
    if os.path.exists(path): old = f"{a.folder}/previous-{datetime.datetime.fromtimestamp(os.path.getmtime(path)):%Y%m%d-%H%M%S}.xlsx"; shutil.copy(path, old); print("the earlier workbook is kept as", old)
    shutil.copyfile(tmp, path); print("file:", path); print("Excel:", excel(path)); bad = check(path, run); print("check against the raw data:", bad[:10] or "no differences")
    print(len(queries), "keywords,", info["tiles"], "places,", info["unique_products"], "products,", len(pages), "product pages,", len(gone), "not available", list(gone))
    print("blank_audit:", info["blank_audit"] or "no gaps"); print("full pages with no ads:", no_ads or "none")
    print("badge and promotion texts (digits as 0):", dict(collections.Counter(re.sub(r"\d+", "0", t) for h in hits for t in h["badges"] + h["promotions"]).most_common()))
    print("page shows another ASIN:", [p for p in pages if read[p]["asin_shown"] != p] or "none")
    names = {str(h["product_id"]): h["name"] for h in hits}; count = collections.Counter(br.get(p, "Unbranded") for p in names); print("brands:", count.most_common(25))
    one = [(br[p], r["page_brand"], p, names[p][:60]) for p, r in pages.items() if p in br and r["page_brand"] and bw.fold(br[p])[:4] not in bw.fold(r["page_brand"])]
    print("brand differs from the product page:", len(one)); [print("  ", *x, sep=" | ") for x in one]
    print("no brand:", len(info["brand_review"])); [print("  ", x["product_id"], "|", x["name"]) for x in info["brand_review"]]

if __name__ == "__main__": main()
