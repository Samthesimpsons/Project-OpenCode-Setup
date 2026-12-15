#!/usr/bin/env python3
"""Prepare the run.json of one keyword for build_workbook.py (Walmart US confectionery run).
Usage: python3 enrich.py run.json all|top300 [--note "Label=Text" ...]
  all     the listing has every page that Walmart serves
  top300  the listing has the top 300 tiles
Sets the subcategory of every product, the focus brands (../focus.json), the run settings, a Summary note per keyword
and the standard notes. --note adds a note for anything that Walmart did during the run. Safe to run twice."""
import argparse, collections, datetime, json, os
from candy_groups import GROUPS, classify

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPES = {"all": ("AllPages", "every page the site serves"), "top300": ("Top300", "top 300 tiles")}
NOTES = [
    ["Location and currency", "Walmart's guest location Sacramento, CA 95829 (store 3081, Sacramento Supercenter) with the shopping mode 'Shipping'. "
                              "Walmart gives this location to a guest whose connection is outside the US. Prices in USD. "
                              "Every results page and product page was checked for this ZIP code and mode."],
    ["Listing source", "walmart.com search across all departments (/search?q=keyword). The results pages were read from the page data "
                       "(__NEXT_DATA__), in the order of the result grid. Carousels between the grid rows ('Explore related items', "
                       "'Only at Walmart'), video ads and Walmart promotion tiles are not result tiles and are not counted."],
    ["Browser", "Windows Chrome, profile Scraper, driven through the Playwright extension. One Walmart guest session for the whole run, "
                "not signed in. The Walmart cookies were kept, because a cookie delete brings Walmart's human check."],
    ["Products with no product page", "These products keep their tile data only. Walmart tiles show no brand, so the brand comes from the "
                                      "product name. Tiles show no size, images, videos or description. A tile with several options shows the "
                                      "lowest option price. Some tiles show no price at all; their price is blank."],
    ["Enhanced content", "Walmart's marketing-description flag on the product page (hasMarketingDescription)."],
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); ap.add_argument("scope", choices=SCOPES)
    ap.add_argument("--note", action="append", default=[], help="Label=Text")
    a = ap.parse_args()
    run = json.load(open(a.run, encoding="utf-8"))

    for p in run["products"].values(): p["group"], p["group_basis"] = classify(p)
    tiles = {}                                                          # products with no product page: classify on their tile
    for h in run["hits"]:                                               # (an entry in products means "page read", so don't add one)
        pid = str(h.get("product_id") or h.get("url"))
        if pid not in run["products"]: h["group"], h["group_basis"] = tiles.setdefault(pid, classify(h))

    for q in run["queries"]:
        pages = max((h["page"] for h in run["hits"] if h["keyword"] == q["keyword"]), default=0)
        if q.get("site_total") is not None:
            q["note"] = (f'Walmart reports {q["site_total"]:,} results. {q.get("collected", 0)} tiles collected from {pages} page(s); '
                         f'{q.get("repeats", 0)} of them show a product again.')

    tag, words = SCOPES[a.scope]
    m = run.setdefault("meta", {})
    m.update(json.load(open(os.path.join(HERE, "..", "focus.json"), encoding="utf-8")))
    m.update(retailer="Walmart", market="US", site="walmart.com", currency="USD", collected=datetime.date.today().isoformat(),
             label=f'{run["queries"][0]["keyword"]}-{tag}-ZIP-95829', group_label="Subcategory", groups=GROUPS,
             scope=f"All tiles per keyword ({words}); product pages for Hershey and the listed competitor brands in the top 300 tiles per keyword")
    m["notes"] = NOTES + [n.split("=", 1) for n in a.note]
    json.dump(run, open(a.run, "w", encoding="utf-8"), ensure_ascii=False)
    print("label:", m["label"], "| product pages:", dict(collections.Counter(p["group"] for p in run["products"].values())),
          "| tiles only:", dict(collections.Counter(g for g, _ in tiles.values())))


if __name__ == "__main__":
    main()
