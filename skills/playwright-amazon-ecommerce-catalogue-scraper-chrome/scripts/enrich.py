#!/usr/bin/env python3
"""Prepare the run.json of one keyword for build_workbook.py (Amazon US Hair Care run).
Usage: python3 enrich.py run.json all|top300 [--note "Label=Text" ...]
  all     the listing has every page that Amazon serves
  top300  the listing has the top 300 tiles
Sets the subcategory of every product, the focus brands (../focus.json), the run settings, a Summary note per keyword
and the standard notes. --note adds a note for anything that Amazon did during the run. Safe to run twice."""
import argparse, collections, datetime, json, os
from hair_groups import classify

HERE = os.path.dirname(os.path.abspath(__file__))
SCOPES = {"all": ("AllPages", "every page the site serves"), "top300": ("Top300", "top 300 tiles")}
NOTES = [
    ["Delivery and currency", "Delivery location Israel and prices in ILS, set in the browser session before each keyword."],
    ["Listing source", "Amazon US Hair Care department for items that ship to Israel (node 11057241). Each keyword was typed into "
                       "the search box of the Hair Care page in a new Amazon session, and the results stayed in Hair Care."],
    ["Browser", "Windows Chrome, profile Scraper, driven through the Playwright extension. Before each keyword, the Amazon cookies "
                "were deleted, so each keyword started a new Amazon session. The HttpOnly cookie sp-cdn and the cookies of other sites stayed."],
    ["Products with no product page", "These products keep their tile data only. Amazon tiles show stock only when it is low and never "
                                      "show 'ships from', so those cells read 'None shown'. A tile that shows 'See options' (several sizes) "
                                      "has no price or delivery line, so its price is blank."],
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

    for q in run["queries"]:                                            # Amazon reports more results than it serves
        pages = max((h["page"] for h in run["hits"] if h["keyword"] == q["keyword"]), default=0)
        if q.get("site_total") is not None:
            q["note"] = (f'Amazon reports {q["site_total"]:,} results. {q.get("collected", 0)} tiles collected from {pages} page(s); '
                         f'{q.get("repeats", 0)} of them show a product again.')

    tag, words = SCOPES[a.scope]
    m = run.setdefault("meta", {})
    m.update(json.load(open(os.path.join(HERE, "..", "focus.json"), encoding="utf-8")))
    m.update(retailer="Amazon", market="US", site="amazon.com", currency="ILS", collected=datetime.date.today().isoformat(),
             label=f'{run["queries"][0]["keyword"]}-{tag}-ship-to-IL', group_label="Subcategory", groups=["Care", "Styling", "Other"],
             scope=f"All tiles per keyword ({words}); product pages for Henkel and competitor brands in the top 300 tiles per keyword")
    m["notes"] = NOTES + [n.split("=", 1) for n in a.note]
    json.dump(run, open(a.run, "w", encoding="utf-8"), ensure_ascii=False)
    print("label:", m["label"], "| product pages:", dict(collections.Counter(p["group"] for p in run["products"].values())),
          "| tiles only:", dict(collections.Counter(g for g, _ in tiles.values())))


if __name__ == "__main__":
    main()
