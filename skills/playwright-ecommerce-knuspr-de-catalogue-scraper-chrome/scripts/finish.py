#!/usr/bin/env python3
"""finish.py <work folder> <output folder> --label LABEL [--brand "ID=Brand" ...] [--partial] [--note "Label=Text" ...]
Joins the reads of each keyword, ranks the products by their typical place and builds one workbook for all keywords.
When the work folder has detail.json, it adds the detail columns and the sheet Specs for the products that were read.
It stops when a keyword has no file or a product page is missing (--partial: build with the pages so far). It changes no file of run.py, so it is safe to run again."""
import argparse, collections, datetime, json, os, re, statistics, subprocess, sys
import build_workbook as bw
from run import keywords, target, wanted
PER_PAGE = 30
DETAILS = [["detail", "Detail scrape", 12], ["origin", "Country of origin", 16], ["images", "# images", 9], ["videos", "# videos", 9],
    ["desc_len", "Description (chars)", 11], ["bullets", "# bullet points", 9], ["summary", "Product summary (site)", 50],
    ["favourites", "Customers with this favourite (site)", 13], ["repeat_share", "Regular buyers % (site)", 12], ["recipes", "# recipes with this product", 11],
    ["price_now", "Price at detail read", 11], ["stock_now", "Stock qty at detail read", 11], ["availability_now", "Availability at detail read", 16],
    ["ingredients", "Ingredients", 50], ["allergens", "Allergens", 30], ["traces", "May contain", 30], ["nutrition", "Nutrition facts", 50],
    ["portion", "Nutrition per", 10], ["kcal", "Energy (kcal)", 9], ["sugar", "Sugar (g)", 9], ["salt", "Salt (g)", 9], ["description_text", "Description (full text)", 60]]

# Allergens that the ingredients name but the allergen field does not. Only clear words: a hit is a fact about the text, not a food-law judgement.
ALLERGENS = {"Glutenhaltiges Getreide": r"weizen|gerste|roggen|dinkel|hafer|gluten(?!frei)", "Sojabohnen": r"soja", "Sesamsamen": r"sesam", "Sellerie": r"sellerie", "Senf": r"senf", "Erdnüsse": r"erdn[uü]ss",
    "Milch": r"(?<!kokos)(?<!soja)milch(?!säure)", "Eier": r"\bei(?:er|gelb)?\b|vollei|hühnerei", "Fisch": r"(?<!tinten)fisch", "Krebstiere": r"garnele|krebs|krabbe", "Weichtiere": r"auster(?!npilz|nseitling)|tintenfisch"}
def allergen_gaps(r):
    text = re.split(r"\bkann\b|\bspuren\b", r["ingredients"], flags=re.I)[0]   # the rest of the text is a "may contain" warning
    return [a for a, words in ALLERGENS.items() if re.search(words, text, re.I) and a not in r["allergens"]]

def save_values(path):                                             # openpyxl writes formulas without results; Excel calculates them and saves the file
    win = lambda p: subprocess.run(["wslpath", "-w", p], capture_output=True, text=True, check=True).stdout.strip()
    r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", win(os.path.join(os.path.dirname(os.path.abspath(__file__)), "save_values.ps1")), win(path)], capture_output=True, text=True, timeout=180)
    return (r.stdout + r.stderr).replace("\r", "").strip()

def join(kw, reads):                                               # one row per product of any read
    places, last = collections.defaultdict(list), {}
    for r in reads:
        for h in r["hits"]: places[h["product_id"]].append(h["position"]); last[h["product_id"]] = h   # the newest read gives price and stock
    def typical(pid):                                              # a read without the product counts as one place after its last product
        p = places[pid] + [len(r["hits"]) + 1 for r in reads if all(h["product_id"] != pid for h in r["hits"])]
        return statistics.median(p), statistics.mean(p)
    out = []
    for i, pid in enumerate(sorted(places, key=typical), 1):
        p = places[pid]
        out.append({**last[pid], "keyword": kw, "position": i, "page": (i - 1) // PER_PAGE + 1, "seen": f"{len(p)} of {len(reads)}", "range": str(min(p)) if min(p) == max(p) else f"{min(p)} - {max(p)}"})
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("out"); ap.add_argument("--label", required=True); ap.add_argument("--partial", action="store_true"); ap.add_argument("--brand", action="append", default=[]); ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args(); queries, hits, times = [], [], []
    for i, kw in enumerate(keywords(a.folder), 1):
        if not os.path.exists(target(a.folder, i)): sys.exit(f"not done: {kw}. Run run.py again.")
        R = json.load(open(target(a.folder, i), encoding="utf-8"))["reads"]; rows = join(kw, R); times += [r["read_at"] for r in R]
        sizes, always = [len(r["hits"]) for r in R], sum(x["seen"] == f"{len(R)} of {len(R)}" for x in rows)
        lo_hi = str(min(sizes)) if min(sizes) == max(sizes) else f"{min(sizes)} to {max(sizes)}"
        note = f"One load of the page shows {lo_hi} products. {len(R)} loads showed {len(rows)} different products; {always} of them were in every load."
        if R[0]["similar"]: note += " Knuspr adds similar products to the matches of this keyword."
        fixed = {r["corrected"] for r in R if r["corrected"]}
        if fixed: note += " Knuspr corrected the keyword to: " + ", ".join(sorted(fixed)) + "."
        queries.append({"keyword": kw, "url": R[0]["url"], "site_total": collections.Counter(r["site_total"] for r in R).most_common(1)[0][0], "note": note}); hits += rows
    rated = any(h["ratings"] for h in hits); ads = [h for h in hits if h["placement"] == "Sponsored"]
    if rated: print("CHECK: some products have ratings now. Read them in knuspr-reader.js:", [(h["product_id"], h["ratings"]) for h in hits if h["ratings"]][:2])
    if ads: print("CHECK: the data marks ads now. Compare them with the live page:", {(h["product_id"], h["promotion_type"]) for h in ads})
    n = len(R); meta = dict(retailer="Knuspr", market="DE", site="knuspr.de", currency="EUR", collected=datetime.datetime.fromisoformat(min(times).replace("Z", "+00:00")).astimezone().date().isoformat(), level=1, label=a.label, brand_fixes=dict(x.split("=", 1) for x in a.brand),
        add=["category", "size", "unit_price", "promotions", "badges", "seller", "seller_type"], drop=["rating", "review_count", "sold_recent", "sold_total", "delivery", "ships_from"],
        hit_extras=[["seen", "Seen in page loads"], ["range", "Places in these loads"]], not_published=["Rating", "# reviews", "Units sold", "Ships from", "GTIN / barcode"],
        scope=f"every product that Knuspr shows for a keyword, joined from {n} loads of the results page", notes=[
        ["Session", "knuspr.de as a guest (not signed in), prices in EUR, delivery to 10115 Berlin (Mitte). Windows Chrome, profile Scraper. Cookies declined."],
        ["Unstable results", f"Knuspr changes the order at each load of the page. For many keywords it also adds similar products, about 25 per load, and not always the same ones. Thus each keyword was loaded {n} times, and the sheets list every product that appeared."],
        ["Search position", f"The typical place of the product: the products are sorted by the median place over {n} loads, and a load without the product counts as a place after the last product. 'Places in these loads' shows the first and the last place. 'Seen in page loads' shows how often the product appeared. A product with a low count is a weak match for the keyword."],
        ["Sponsored / Organic", "Knuspr showed no ads in the search results: no tile had an ad label, and no product had an ad mark in the site data. All places are organic."],
        ["Price", "The price on the tile for a guest. An offer such as '-10 % für dich' is included in the price, and Original price is the struck-through price."],
        ["Stock qty", "The number of pieces that a shopper can order now, from the site data. Knuspr limits an order to 50 pieces, so 50 means 50 or more. 0 means sold out. It changes during the day."],
        ["Seller type (1P / 3P)", "Knuspr is a supermarket that sells its own stock, so every product is 1P."],
        ["Delivery", "Delivery is per order and not per product: the minimum order is 20 EUR, and the first order has free delivery (2026-12-15)."],
        ["Brand", "Brand source 'Site' is Knuspr's own brand field. 'Product name (reviewed)' is a brand that was read from the name, because Knuspr gives no brand for the product."],
        ["Not collected", "This is a simple scrape of the search results. No product pages were opened, so there is no description, ingredients or nutrition data. Recipes in the results are not products, so they are left out."]] + [x.split("=", 1) for x in a.note])
    f, products = os.path.join(a.folder, "detail.json"), {}
    if os.path.exists(f):                                          # the simple columns keep their search-result values; the product pages only add columns
        read, want = json.load(open(f, encoding="utf-8")), wanted(a.folder); ids = {h["product_id"] for hs in want.values() for h in hs}; left = ids - set(read)
        if left and not a.partial: sys.exit(f"{len(left)} product pages are not read yet. Run 'run.py <work folder> details' again, or use --partial.")
        gone = {i for i in ids & set(read) if read[i].get("gone")}
        for i in ids & set(read) - gone: read[i]["portion"] = re.sub(r"(\d)(g|ml)$", r"\1 \2", read[i]["portion"])   # Knuspr writes "100 g" and "100g"
        products = {i: {**{"x_" + k: read[i][k] for k, *_ in DETAILS}, "specs": read[i]["specs"]} for i in sorted(ids & set(read) - gone)}
        for h in hits: h["x_detail"] = "Page not available" if h["product_id"] in gone else "No"
        when = sorted(datetime.datetime.fromisoformat(read[i]["read_at"].replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M") for i in products)
        meta.update(extras=[["x_" + k, *rest] for k, *rest in DETAILS], detail_keys=["x_" + x[0] for x in DETAILS], detail_sheets=True)
        meta["notes"] = [x for x in meta["notes"] if x[0] != "Not collected"] + [
            ["Products", f"{len(hits)} result places; {len({h['product_id'] for h in hits})} different products. Product pages read: {len(products)}" + (f"; {len(gone)} pages do not exist any more" if gone else "") + ". The other products carry search-result data only."],
            ["Scope", f"{len(queries)} keywords; {meta['scope']}. Simple scrape for all products, and a detail scrape (product page) for the listed brands."],
            ["Detail scrape", "Filter 'Detail scrape' = Yes. The columns with the brown header come from the product page and are filled for these brands only: " + ", ".join(f"{b} ({len(hs)})" for b, hs in want.items() if hs) + ". For all other products these columns are empty."],
            ["Brands not found", "These brands of the request, and these private labels of Knuspr, have no product in the search results: " + (", ".join(b for b, hs in want.items() if not hs) or "none") + "."],
            ["Time of the details", f"Product pages were read from {when[0]} to {when[-1]} (local time of the computer), after the search results. Price and stock can change in that time. 'Price' and 'Stock qty' are from the search results; the columns 'at detail read' are from the product page."],
            ["Detail columns", "Product summary: Knuspr's own short text about the product. Customers with this favourite: 'N Kunden haben das Produkt als Favorit'. Regular buyers %: 'N % der Kunden kaufen regelmäßig'. Nutrition per: the amount that the nutrition values refer to. 'None shown' means that the product page shows nothing for this field. Knuspr shows no EAN, no reviews and no seller address field; an importer address can be part of the description."],
            ["Specs sheet", "One row for each nutrition value and product attribute of the products with a detail scrape, with Knuspr's German labels."]]
    gaps = {one["name"]: g for one in {h["product_id"]: h for h in hits}.values() if one["product_id"] in products and (g := allergen_gaps(read[one["product_id"]]))}
    if gaps: meta["notes"].append(["Allergen gaps", f"{len(gaps)} product(s) name an allergen in 'Ingredients' that Knuspr does not list in its allergen field: " + "; ".join(f"{n} ({', '.join(g)})" for n, g in gaps.items())
        + ". This is a word check on the ingredients. The columns show what Knuspr shows. Use 'Ingredients' too, and not only 'Allergens'."])
    run = {"meta": meta, "queries": queries, "hits": hits, "products": products, "failures": []}
    json.dump(run, open(os.path.join(a.folder, "run-final.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(a.out, exist_ok=True); path, info = bw.build(run, a.out); one = {h["product_id"]: h for h in hits}.values(); C = collections.Counter
    print("file:", path); print("product pages:", len(products)); print("allergen gaps:", gaps or "none"); print(len(queries), "keywords,", info["tiles"], "places,", info["unique_products"], "products"); print("blank_audit:", info["blank_audit"] or "no gaps")
    print("no brand:", [(x["product_id"], x["name"]) for x in info["brand_review"]] or "none")
    print("offers:", dict(C(p for h in one for p in h["promotions"])), "| badges:", dict(C(b for h in one for b in h["badges"])), "| availability:", dict(C(h["availability"] for h in one)))
    print("stock above 50 or a limit other than 50:", [(h["product_id"], h["stock_qty"]) for h in one if h["stock_qty"] > 50 or (h["stock_is_limit"] and h["stock_qty"] != 50)] or "none")
    print("== Excel"); saved = save_values(path); print(saved)
    if not saved.endswith("saved with values"): sys.exit("ERROR: the file has no formula results, so some apps show the Summary as 0. Fix the cause and run this again.")

if __name__ == "__main__": main()
