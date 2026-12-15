#!/usr/bin/env python3
"""finish.py <work folder> <output folder> --label LABEL [--partial] [--note "Label=Text" ...]
Joins the checkpoints (part-<n>.json) of a run, sets the brands and the notes, and builds one workbook for all keywords.
When the work folder has detail-<n>.json files, it adds the detail columns and the sheet Specs for the products that were read.
It stops when a keyword is not complete. --partial builds the complete keywords only. It changes no checkpoint, so it is safe to run again."""
import argparse, collections, datetime, json, os, re, subprocess, sys
import build_workbook as bw
from run import details, keywords, parts, wanted
HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = re.compile(r"^(Hammer-Preis|Bestseller|[\d.,]+\s?[%€]? Gutschein|\d+% ab \d+ Stück|Xmas Deals)$")   # texts that were compared with the live page

DETAILS = [["detail", "Detail scrape", 12], ["category_path", "Category path (full)", 40], ["net_content", "Net content", 12], ["weight", "Weight", 10], ["food_name", "Legal food name", 30],
    ["images", "# images"], ["videos", "# videos"], ["rich_content", "Enhanced content"], ["desc_len", "Description (chars)"], ["bullets", "# bullet points"], ["attributes", "# product attributes"],
    ["variants", "# variants"], ["variant_list", "Variants", 30], ["star_counts", "Rating breakdown", 30], ["ai_summary", "Review summary (site AI overview)", 50], ["bestseller", "Bestseller"],
    ["stock", "Stock qty"], ["price_now", "Price at detail read"], ["other_offers", "# other offers"], ["other_lowest", "Lowest other offer (as shown)"],
    ["delivery_time", "Delivery time"], ["ships_country", "Ships from"], ["return_days", "Return period (days)"],
    ["ingredients", "Ingredients", 50], ["nutrition", "Nutrition facts", 50], ["allergens", "Allergens", 40], ["storage", "Storage and use", 30], ["food_company", "Food company", 30], ["mpn_code", "MPN"], ["description_text", "Description (full text)", 60]]
def save_values(path):                                            # openpyxl writes formulas without results; Excel calculates them and saves the file
    win = lambda p: subprocess.run(["wslpath", "-w", p], capture_output=True, text=True, check=True).stdout.strip()
    r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", win(os.path.join(HERE, "save_values.ps1")), win(path)], capture_output=True, text=True, timeout=180)
    return (r.stdout + r.stderr).replace("\r", "").strip()
def lines(name): return [x.strip() for x in open(os.path.join(HERE, "..", name), encoding="utf-8") if x.strip() and x[0] != "#"]
PAIRS = [(bw.fold(a.lstrip("^")), a.startswith("^"), l[0] == "~", l.lstrip("~").split("|")[0].lstrip("^")) for l in lines("brands.txt") for a in l.lstrip("~").split("|")]
NOT_BRAND = [bw.fold(x) for x in lines("distributors.txt")]
def find(text):                                                    # earliest listed brand in a text; resellers only when there is no other brand
    n = " " + bw.fold(text) + " "; hit = [(res, n.find(f" {a} "), -len(a), disp) for a, start, res, disp in PAIRS if f" {a} " in n and (not start or n.startswith(f" {a} "))]
    return min(hit)[3] if hit else None
def brand(name, maker):                                            # (brand, source): the name first, because the manufacturer is often a distributor
    b = find(name)
    if b: return b, "Product name"
    m = bw.fold(maker)
    if m and not any(m == d or m.startswith(d + " ") for d in NOT_BRAND): return find(maker) or maker, "Site (manufacturer)"
    return None, None

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder"); ap.add_argument("out"); ap.add_argument("--label", required=True); ap.add_argument("--partial", action="store_true"); ap.add_argument("--note", action="append", default=[])
    a = ap.parse_args(); runs = [json.load(open(p, encoding="utf-8")) for p in parts(a.folder)]; queries, hits = [], []
    for kw in keywords(a.folder):
        r = next((r for r in reversed(runs) if any(q["keyword"] == kw for q in r["queries"])), None)
        if not r:
            if a.partial: print("left out, not complete:", kw); continue
            sys.exit(f"not complete: {kw}. Run start again, or use --partial.")
        hs = sorted((h for h in r["hits"] if h["keyword"] == kw), key=lambda h: h["position"]); q = dict(next(q for q in r["queries"] if q["keyword"] == kw))
        assert [h["position"] for h in hs] == list(range(1, len(hs) + 1)), f"{kw}: positions have gaps"
        q["note"] = (f'Kaufland reports {q["site_total"]:,} results. {len(hs)} places collected from {max((h["page"] for h in hs), default=0)} page(s)'
                     + (", the end of the list. " if len(hs) < 300 else ". ") + f'{len(hs) - len({h["product_id"] for h in hs})} of them show a product again.')
        queries.append(q); hits += hs
    odd = collections.Counter()
    for h in hits:
        h["manufacturer"] = h["brand"]; h["brand"], src = brand(h["name"], h["brand"])
        if src: h["brand_source"] = src
        odd.update(x for x in h["promotions"] + h["badges"] if not KNOWN.match(x))
    days = sorted({r["meta"]["started"][:10] for r in runs} | {datetime.date.fromtimestamp(os.path.getmtime(parts(a.folder)[-1])).isoformat()})
    meta = dict(retailer="Kaufland", market="DE", site="kaufland.de", currency="EUR", collected=days[0], level=1, label=a.label,
        add=["category", "unit_price", "promotions", "badges", "seller", "seller_type", "gtin"], drop=["sold_recent", "sold_total", "stock_qty", "ships_from"],
        extras=[["manufacturer", "Manufacturer (site)"], ["shipping_fee", "Shipping fee EUR (site)"]],
        scope="top 300 result places per keyword, ads included (39 places per results page)",
        not_published=["Units sold", "Stock qty", "Ships from"], notes=[
        ["Session", f"kaufland.de as a guest (not signed in), prices in EUR. Windows Chrome, profile Scraper. Collected {' to '.join(dict.fromkeys([days[0], days[-1]]))}."],
        ["Postal code", "Kaufland.de has no postal code or delivery location for a guest. An address is entered only at the checkout. The shipping fee and the delivery dates are per offer, for all of Germany."],
        ["Places", "A results page has 39 products and one promotion tile. Promotion tiles, banners and the sponsored strip 'Top-bewertet: 4 Sterne & mehr' are not result places, so they are left out and not counted."],
        ["Sponsored / Organic", "From Kaufland's own ad data on each tile (the label 'Gesponsert'). A full results page has up to 8 ads. Kaufland often shows a product as an ad and again as an organic result. Ads change between visits."],
        ["Brand", "The brand comes from the product name, with a checked brand list, and then from Kaufland's manufacturer field. The manufacturer is often an importer or a reseller, so its raw value is in its own column. 'Unbranded' means that the name has no known brand and the manufacturer is not a brand."],
        ["Original price", "The struck-through price on the tile. It is blank when Kaufland shows no discount."],
        ["Listing badges", "'Hammer-Preis' is Kaufland's label for a low price in comparison with other German shops."],
        ["Seller type (1P / 3P)", "1P = sold by Kaufland itself (direct sale in Kaufland's data); 3P = sold by a marketplace seller. Each tile shows the best offer only."],
        ["GTIN / barcode", "The EAN in Kaufland's data for the product."],
        ["Not collected", "This is a simple scrape of the search results. No product pages were opened, so there is no description, review text, product video or size attribute."]] + [n.split("=", 1) for n in a.note])
    read, gone = details(a.folder); products = {}
    if read:                                                       # the simple columns keep their search-result values; the product pages only add columns
        ids = {h["product_id"] for h in hits}; want = wanted(a.folder); left = [i for i in want if i in ids and i not in read and i not in gone]
        if left and not a.partial: sys.exit(f"{len(left)} product pages are not read yet. Run details again, or use --partial.")
        names, when = open(a.folder + "/detail-brands.txt", encoding="utf-8").read().split("\n"), sorted(datetime.datetime.fromisoformat(r["read_at"].replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M") for r in read.values())
        for h in hits: h["x_detail"] = "Page not available" if h["product_id"] in gone else "No"
        products = {i: {**{"x_" + k: r.get(k) for k, *_ in DETAILS}, "specs": r["specs"]} for i, r in read.items() if i in ids}   # "x_": the builder uses some of these names itself
        found = collections.Counter(h["brand"] or h["manufacturer"] for h in {h["product_id"]: h for h in hits}.values() if h["product_id"] in want)
        missing = [n.strip() for n in names if n.strip() and bw.fold(n) not in {bw.fold(f) for f in found}]
        meta.update(extras=meta["extras"] + [["x_" + k, *rest] for k, *rest in DETAILS], detail_keys=["x_" + x[0] for x in DETAILS], detail_sheets=True, not_published=["Units sold"])
        meta["notes"] = [n for n in meta["notes"] if n[0] != "Not collected"] + [
            ["Products", f"{len(hits)} result places; {len(ids)} different products. Product pages read: {len(products)}" + (f"; {len(gone)} more pages could not be opened (HTTP 404)" if gone else "") + ". The other products carry search-result data only."],
            ["Scope", f"{len(queries)} keywords; {meta['scope']}. Simple scrape for all products, and a detail scrape (product page) for the brands in 'Detail scrape'."],
            ["Detail scrape", "Filter 'Detail scrape' = Yes. The columns with the brown header come from the product page and are filled for these brands only: " + ", ".join(f"{b} ({n})" for b, n in found.most_common()) + ". For all other products these columns are empty."],
            ["Brands not found", "These brands of the request have no product in the search results: " + (", ".join(missing) or "none") + "."],
            ["Time of the details", f"Product pages were read from {when[0]} to {when[-1]} (local time of the computer), after the search results. Stock, offers and prices can change in that time. 'Price' is the price in the search results; 'Price at detail read' is the price on the product page."],
            ["Detail columns", "Stock qty: the amount that the seller offers. # other offers: other sellers' offers for the same product; the lowest one is as Kaufland shows it ('Neu & gebraucht ab'). Enhanced content: Kaufland's rich content below the description. Rating breakdown: number of ratings per star; Kaufland shares ratings between variants of a product. Ingredients, nutrition facts and allergens are the seller's entries, and some are incomplete, for example 'see packaging'."],
            ["Specs sheet", "One row for each product attribute of the products with a detail scrape, as Kaufland shows it."]]
    run = {"meta": meta, "queries": queries, "hits": hits, "products": products, "failures": []}
    json.dump(run, open(os.path.join(a.folder, "run-final.json"), "w", encoding="utf-8"), ensure_ascii=False)
    os.makedirs(a.out, exist_ok=True); path, info = bw.build(run, a.out)
    print("file:", path); print("product pages:", len(products), "read,", len(gone), "not available", list(gone)); print(len(queries), "keywords,", info["tiles"], "places,", info["unique_products"], "products"); print("blank_audit:", info["blank_audit"] or "no gaps")
    one = {h["product_id"]: h for h in hits}.values()
    print("brands:", collections.Counter(h["brand"] for h in one).most_common(25)); print("brand source:", collections.Counter(h.get("brand_source") for h in one))
    print("badge or promotion texts not checked against the live page:", dict(odd) or "none")
    print("manufacturer used as brand, check for distributors:", collections.Counter(h["brand"] for h in one if h.get("brand_source") == "Site (manufacturer)").most_common())
    print("no brand:", len(info["brand_review"])); [print("  ", x["product_id"], one_m, "|", x["name"]) for x in info["brand_review"] for one_m in [next(h["manufacturer"] for h in one if h["product_id"] == x["product_id"])]]
    print("== Excel"); saved = save_values(path); print(saved)
    if not saved.endswith("saved with values"): sys.exit("ERROR: the file has no formula results, so some apps show the Summary as 0. Fix the cause and run this again.")

if __name__ == "__main__": main()
