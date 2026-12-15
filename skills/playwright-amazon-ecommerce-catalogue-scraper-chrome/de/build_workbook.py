#!/usr/bin/env python3
"""Standard e-commerce scrape workbook.  Usage: python3 build_workbook.py run.json [-o OUTDIR]
A copy of the builder of the ecommerce-catalogue-scraper skill, for amazon.de. Changes: German pack words, the column "Scrape detail" with simple_unread (products whose
page was not read keep the Simple columns), and the price fields of a product page stay together.
Sheets: Summary | Products | Keyword Hits | (level 4: Variants, Media, Sections, Specs) | Notes"""
import json, re, os, argparse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as CL

# key, header, min detail level (1 Simple, 2 Standard, 3 Detailed, 4 Full), width, number format
PRODUCTS = [
 ("n", "#", 1, 5, "0"), ("brand", "Brand", 1, 18, None), ("brand_source", "Brand source", 1, 14, None), ("name", "Product name", 1, 50, None),
 ("detail", "Scrape detail", 1, 12, None),
 ("group", "{G}", 1, 14, None), ("group_basis", "{G} basis", 1, 34, None),
 ("category", "Category path", 2, 36, None),
 ("size", "Size (as stated)", 2, 14, None), ("pack_count", "Pack count", 2, 8, "0"), ("size_source", "Size source", 2, 14, None),
 ("kw_matched", "Keywords matched", 1, 30, None), ("kw_n", "# keywords matched", 1, 10, "0"),
 ("best_pos", "Best search position", 1, 10, "0"), ("best_page", "Results page (best position)", 1, 10, "0"),
 ("best_org", "Best organic rank", 1, 10, "0"),
 ("positions", "Search positions (keyword #position, S = sponsored)", 1, 44, None),
 ("placement", "Sponsored / Organic", 1, 12, None),
 ("n_spons", "# sponsored appearances", 1, 11, "0"), ("n_org", "# organic appearances", 1, 11, "0"),
 ("price", "Price", 1, 11, "#,##0.00"), ("original_price", "Original price", 1, 11, "#,##0.00"),
 ("discount", "Discount %", 1, 10, "0.0%"), ("currency", "Currency", 1, 9, None),
 ("unit_price", "Unit price (as shown)", 2, 18, None),
 ("promotions", "Promotions (as shown)", 2, 36, None), ("badges", "Listing badges", 2, 22, None),
 ("rating", "Rating", 1, 8, "0.0#"), ("review_count", "# reviews", 1, 10, "#,##0"),
 ("sold_recent", "Units sold, recent (as shown)", 1, 14, None), ("sold_total", "Units sold, total (as shown)", 1, 14, None),
 ("review_sentiment", "Review sentiment", 2, 12, None),
 ("review_summary", "Review summary (site AI overview)", 2, 60, None),
 ("sentiment_source", "Sentiment source", 2, 18, None),
 ("review_pos", "Praised for", 3, 30, None), ("review_neg", "Criticised for", 3, 30, None),
 ("reviews_with_text", "# reviews with text", 3, 10, "#,##0"),
 ("rating_breakdown", "Rating breakdown (5 to 1 star)", 3, 24, None), ("qa_count", "# Q&A", 3, 8, "#,##0"),
 ("availability", "Availability", 1, 13, None), ("stock_qty", "Stock qty", 1, 9, "#,##0"),
 ("delivery", "Delivery (as shown)", 1, 36, None), ("ships_from", "Ships from", 1, 12, None),
 ("fulfilment", "Fulfilled by", 2, 16, None),
 ("seller", "Seller", 2, 24, None), ("seller_type", "Seller type (1P / 3P)", 2, 10, None),
 ("official_store", "Official store badge", 2, 10, None),
 ("seller_rating", "Seller rating", 3, 9, None), ("other_sellers", "# other sellers", 3, 9, "0"),
 ("variant_count", "# variants", 2, 9, "0"), ("variant_names", "Variant names", 3, 30, None),
 ("image_count", "# images", 2, 9, "0"), ("video_count", "# videos", 2, 9, "0"),
 ("video_types", "Video types", 3, 20, None),
 ("enhanced", "Enhanced content", 2, 10, None), ("enhanced_type", "Enhanced content type", 3, 24, None),
 ("enhanced_images", "# enhanced content images", 3, 10, "0"),
 ("enhanced_chars", "Enhanced content (chars)", 3, 10, "#,##0"),
 ("desc_chars", "Description (chars)", 2, 11, "#,##0"), ("bullet_count", "# bullet points", 3, 9, "0"),
 ("attr_count", "# product attributes", 3, 10, "0"), ("total_chars", "Total text (chars)", 3, 11, "#,##0"),
 ("sku", "SKU", 4, 16, None), ("gtin", "GTIN / barcode", 4, 16, None), ("mpn", "MPN", 4, 14, None),
 ("description", "Description (full text)", 4, 70, None), ("video_urls", "Video URLs", 4, 40, None),
 ("EXTRAS", "", 1, 14, None),
 ("product_id", "Product ID", 1, 16, None), ("url", "URL", 1, 46, None), ("image", "Main image", 1, 30, None),
]
HITS = [
 ("keyword", "Keyword / listing", 1, 30, None), ("position", "Search position", 1, 10, "0"),
 ("page", "Results page", 1, 9, "0"), ("placement", "Sponsored / Organic", 1, 12, None),
 ("ad_slot", "Ad slot", 1, 8, "0"), ("organic_rank", "Organic rank", 1, 9, "0"),
 ("brand", "Brand", 1, 18, None), ("name", "Product name", 1, 50, None), ("group", "{G}", 1, 14, None),
 ("price", "Price", 1, 11, "#,##0.00"), ("rating", "Rating", 1, 8, "0.0#"),
 ("review_count", "# reviews", 1, 10, "#,##0"), ("sold_recent", "Units sold, recent (as shown)", 1, 14, None),
 ("availability", "Availability", 1, 13, None), ("delivery", "Delivery (as shown)", 1, 30, None),
 ("promotions", "Promotions (as shown)", 2, 30, None), ("seller_type", "Seller type (1P / 3P)", 2, 10, None),
 ("image_count", "# images", 2, 9, "0"), ("video_count", "# videos", 2, 9, "0"),
 ("enhanced", "Enhanced content", 2, 10, None), ("desc_chars", "Description (chars)", 2, 11, "#,##0"),
 ("product_id", "Product ID", 1, 16, None), ("url", "URL", 1, 46, None),
]
LEVELS = {1: "Simple", 2: "Standard", 3: "Detailed", 4: "Full"}
TILE = {"brand", "name", "price", "rating", "review_count", "sold_recent", "availability", "delivery", "ships_from", "promotions", "badges"}   # read from every search tile
FONT, BOLD = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="1F3864")

NONE = "None shown"                                               # the page was checked and shows nothing for this field
def blank(v): return v is None or v == "" or v == [] or v == {}
def missing(v): return v is None                                   # not collected (a gap) - "", [] and 0 are real answers
def merge(p, d, prefer):                                           # keep the best value: something > checked-empty > missing
    for k, v in d.items():
        cur = p.get(k)
        if missing(v): continue
        if missing(cur) or (blank(cur) and not blank(v)) or (prefer and not blank(v)): p[k] = v
def clean(v):
    if isinstance(v, bool): return "Yes" if v else "No"
    if isinstance(v, (list, tuple)): v = " | ".join(str(x) for x in v if not blank(x))
    if isinstance(v, str):
        v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v).strip()[:32000]
        if re.fullmatch(r"-?\d+(\.\d+)?", v) and not (len(v) > 1 and v[0] == "0" and "." not in v) and len(v) < 12:
            return float(v) if "." in v else int(v)
    return v

UNIT = r"(ml|millilit(?:re|er)s?|l|lit(?:re|er)s?|cl|kg|kilograms?|g|gm|grams?|mg|fl\.? ?oz|fluid ounces?|ounces?|oz|lbs?|pounds?|capsules|caps|tablets|tabs|chews|sachets|sheets|wipes|pieces|pcs|count|ct|rolls|bags|cm|mm|m|inch|inches)"
PACK = r"packung mit (\d{1,3})\b|\b(\d{1,3})er[- ]?(?:pack|set)|(?:pack|set|bundle|box|case) of (\d{1,3})\b|\b(\d{1,3})\s?-?\s?(?:pack|pk)\b|\b(\d{1,3})\s?[x\u00d7]\s?(?=\d)|[x\u00d7]\s?(\d{1,3})\b(?!\s?[a-z])"
def parse_size(name):
    """Size and pack count as written in a product name: '2 x 350ml' -> ('350ml', 2); '85g (Pack of 3)' -> ('85g', 3)."""
    s = str(name or ""); m = re.search(PACK, s, re.I); pack = int(next(g for g in m.groups() if g)) if m else None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s?-?\s?(?:soft )?" + UNIT + r"\b", s, re.I)
    return (re.sub(r"\s+", " ", m.group(0)).strip() if m else None), pack

NO_BRAND = re.compile(r"^(no ?brand|nobrand|generic|unbranded|oem|none|n/?a|-)$", re.I)
GENERIC = set("sg singapore ready stock local instock official store shop sale promo new hot free bundle pack set of best bestseller seller deal offer "
              "limited time top value big bucket cheapest wholesale mix match small medium large mini size sizes buy get gift mall the and for with".split())
TAG = r"(?:[\[\(\u3010<][^\]\)\u3011>]{0,40}[\]\)\u3011>]|[^\w\s]+|(?:sg|local|ready|in|stock|instock|new|hot|offer|sale)\b[\s:/-]*)"
def fold(s):
    import unicodedata
    s = re.sub(r"['\u2018\u2019`\u00b4]", "", str(s))                # L'Oreal and L\u2019Oreal fold the same
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()
def head_of(name):                                                 # the name without leading [tags], emoji and "SG ready stock"-type words
    return re.sub(r"^(?:\s*" + TAG + r")+\s*", "", str(name or ""), flags=re.I)
def leading_brands(names):
    """Brand-like opening words shared by 2+ product names in the run (e.g. 'Kerastase', "L'Oreal Professionnel"). Words common
    across the whole run (over 6% of names, such as 'shampoo' or 'freeze') are product words, not brands."""
    import collections
    heads = [fold(head_of(n)).split() for n in names]; df = collections.Counter(w for h in heads for w in set(h))
    late = collections.Counter(w for h in heads for w in set(h[2:]) if w not in h[:2])                # seen away from the start
    ok = lambda w: not re.search(r"\d", w) and w not in GENERIC and (df[w] <= max(2, 0.06 * len(heads)) or late[w] <= 0.2 * df[w])
    seen = collections.Counter(" ".join(h[:k]) for h in heads for k in (1, 2) if len(h) >= k and all(ok(w) for w in h[:k]))
    return {k for k, c in seen.items() if c >= 2 and len(k) >= 3}
def brand_from_name(name, known, seller, repeated):
    """Brand read from the product name: a brand the site gives elsewhere in this run, a [Maker] tag at the start, or the seller's
    own name. Opening words shared by several products are only suggestions (see leading_brands), for Claude to review."""
    n = str(name or ""); h = head_of(n); fh = " " + fold(h) + " "
    def as_written(k):                                             # the words as they appear in the name
        words = k.split(); m = re.match(r"\s*((?:\S+\s+){%d}\S+?)(?=[\s,|:;-]|$)" % (len(words) - 1), h)
        return m.group(1).strip(" ,|:;-") if m else k.title()
    for k in sorted(known, key=len, reverse=True):
        if k and fh.startswith(" " + k + " "): return known[k], "Product name (brand known from site)"
    m = re.match(r"\s*[\[\u3010]([^\]\u3011]{2,25})[\]\u3011]", n)
    if m and len(m.group(1).split()) <= 2 and not (set(fold(m.group(1)).split()) & GENERIC) and not re.search(r"\d", m.group(1)): return m.group(1).strip(), "Product name ([maker] tag)"
    s = fold(seller)
    if s and len(s) >= 4 and (" " + s + " ") in " " + fold(n) + " ": return str(seller).strip(), "Seller name in product name"
    for w in re.split(r"[^A-Za-z0-9&'\u00C0-\u024F]+", str(seller or "")):
        if len(w) >= 4 and fold(w) not in GENERIC and fh.startswith(" " + fold(w) + " "): return as_written(fold(w)), "Seller name in product name"
    return None, None

def sheet(wb, title, cols, rows, freeze="B2", links=()):
    ws = wb.create_sheet(title)
    for c, (_, head, _, width, _) in enumerate(cols, 1):
        cell = ws.cell(1, c, head); cell.font, cell.fill = HEAD, FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[CL(c)].width = width
    ws.row_dimensions[1].height = 42
    for r, row in enumerate(rows, 2):
        for c, (key, _, _, _, fmt) in enumerate(cols, 1):
            v = row.get(key)
            if missing(v) or (blank(v) and title == "Summary"): continue
            if blank(v): v = 0 if fmt and fmt[0] in "#0" and key != "price" else NONE   # a price of 0 would pull the averages down
            is_formula = key == "discount" or (title == "Summary" and isinstance(v, str) and v.startswith("="))
            cell = ws.cell(r, c, v if is_formula else clean(v)); cell.font = FONT
            if not is_formula and isinstance(cell.value, str) and cell.value.startswith("="): cell.data_type = "s"   # page text is never a formula
            if fmt and not isinstance(cell.value, str) or is_formula and fmt: cell.number_format = fmt
            if key in links and isinstance(v, str) and v.startswith("http") and r < 60000: cell.hyperlink = v
    ws.freeze_panes = freeze
    if rows: ws.auto_filter.ref = f"A1:{CL(len(cols))}{len(rows) + 1}"
    return ws

def build(run, outdir="."):
    meta, queries, hits, pdp = run.get("meta", {}), run.get("queries", []), run.get("hits", []), run.get("products", {})
    level, G = int(meta.get("level", 2)), meta.get("group_label") or "Group"
    add, drop = set(meta.get("add", [])), set(meta.get("drop", []))
    extras = [tuple(e) for e in meta.get("extras", [])]          # [[key, header], ...] site-specific columns
    kw_order = [q["keyword"] for q in queries] or list(dict.fromkeys(h.get("keyword", "") for h in hits))

    # --- ranks: position counts every tile; organic rank / ad slot count within their own kind
    by_kw = {}
    for h in hits: by_kw.setdefault(h.get("keyword", ""), []).append(h)
    for kw, hs in by_kw.items():
        hs.sort(key=lambda h: h.get("position") or 10**9); o = s = 0
        for i, h in enumerate(hs, 1):
            h.setdefault("position", i)
            h["placement"] = "Sponsored" if str(h.get("placement", "")).lower().startswith("s") else "Organic"
            if h["placement"] == "Sponsored": s += 1; h.setdefault("ad_slot", s)
            else: o += 1; h.setdefault("organic_rank", o)
    hits = [h for kw in kw_order for h in by_kw.get(kw, [])] + [h for kw in by_kw if kw not in kw_order for h in by_kw[kw]]

    # --- one row per unique product: product-page value first, then the listing tile's
    prods = {}
    for h in hits:
        pid = str(h.get("product_id") or h.get("url") or h.get("name")); h["_pid"] = pid
        p = prods.setdefault(pid, {"product_id": h.get("product_id"), "_hits": []}); p["_hits"].append(h)
        merge(p, {k: v for k, v in h.items() if k not in ("keyword", "position", "page", "placement", "ad_slot", "organic_rank", "_pid")}, False)
    for pid, d in pdp.items():
        p = prods.setdefault(str(pid), {"product_id": pid, "_hits": []}); p["_read"] = True
        merge(p, d, True)                                          # a product-page value beats the tile's
        for k in ("price", "original_price", "unit_price"): p[k] = d.get(k)   # these belong together, so an empty value of the page wins over the older tile too
        if not blank(d.get("price")): p["offer_low"] = p["offer_count"] = None

    # --- brand: never blank. Site value, else read from the name, else "Unbranded"; one spelling per brand across the run
    forms = {}
    for p in prods.values():
        b0 = p.get("brand")
        if not blank(b0) and NO_BRAND.match(str(b0).strip()): p["_site_no_brand"] = True; p["brand"] = None
        elif not blank(b0): forms.setdefault(fold(b0), []).append(str(b0).strip())
    canon = {k: max(set(v), key=lambda s: (v.count(s), not s.isupper())) for k, v in forms.items()}
    repeated = leading_brands([p.get("name") for p in prods.values()]) - set(canon)
    fixes = {str(k): v for k, v in (meta.get("brand_fixes") or {}).items()}   # brands Claude read from product names after review
    brand_review = []
    for pid, p in prods.items():
        if pid in fixes: p["brand"], p["brand_source"] = fixes[pid], "Product name (reviewed)"
    for p in prods.values():
        if not blank(p.get("brand")):
            p["brand"] = canon.get(fold(p["brand"]), p["brand"]); p.setdefault("brand_source", "Site")
        else:
            b1, src = brand_from_name(p.get("name"), canon, p.get("seller"), repeated)
            p["brand"], p["brand_source"] = (b1, src) if b1 else ("Unbranded", "Site says no brand" if p.get("_site_no_brand")
                                                                  else "None found" if p.get("_read") else "None found (product page not read)")
            if b1: p["brand"] = canon.get(fold(b1), b1)
            else:
                fh = " " + fold(head_of(p.get("name"))) + " "
                sug = next((k for k in sorted(repeated, key=len) if fh.startswith(" " + k + " ")), None)
                brand_review.append({"product_id": p.get("product_id"), "name": str(p.get("name"))[:90], "seller": p.get("seller"), "suggestion": sug})
    has_ratings = any(not blank(p.get("review_count")) for p in prods.values())
    published = {k for p in prods.values() for k, v in p.items() if not missing(v)}   # fields this retailer gives for at least one product
    for p in prods.values():
        hs = p["_hits"]; kws = list(dict.fromkeys(h["keyword"] for h in hs))
        sp, og = [h for h in hs if h["placement"] == "Sponsored"], [h for h in hs if h["placement"] == "Organic"]
        best = min(hs, key=lambda h: h["position"], default=None)
        p.update(kw_matched=", ".join(kws), kw_n=len(kws) or None,
                 best_pos=best and best["position"], best_page=best and best.get("page"),
                 best_org=min((h["organic_rank"] for h in og), default=None),
                 positions=" | ".join(f'{h["keyword"]} #{h["position"]}' + (" S" if h["placement"] == "Sponsored" else "") for h in hs),
                 placement=("Both" if sp and og else "Sponsored" if sp else "Organic" if og else None),
                 n_spons=len(sp) if hs else None, n_org=len(og) if hs else None)
        p.setdefault("currency", meta.get("currency"))
        if blank(p.get("review_count")) and blank(p.get("rating")) and has_ratings: p["review_count"], p["rating"] = 0, 0   # a tile with no rating block has no ratings
        elif p.get("review_count") == 0 and blank(p.get("rating")): p["rating"] = 0
        if p.get("review_count") == 0:                             # no ratings: every review field has a definite answer
            for k in ("rating_breakdown", "review_summary", "review_pos", "review_neg"):
                if missing(p.get(k)) and k in published: p[k] = "No ratings" if k == "rating_breakdown" else ""
            if blank(p.get("review_sentiment")): p["review_sentiment"], p["sentiment_source"] = "No ratings", "Star rating"
            for k in ("reviews_with_text", "qa_count"):
                if missing(p.get(k)) and p.get("_read") and k in published: p[k] = 0
        if p.get("enhanced") is False:
            for k, v in (("enhanced_type", ""), ("enhanced_images", 0), ("enhanced_chars", 0)):
                if missing(p.get(k)) and k in published: p[k] = v
        if p.get("video_count") == 0 and missing(p.get("video_types")) and "video_types" in published: p["video_types"] = ""
        try: rt, rc = float(p.get("rating") or 0), float(p.get("review_count") or 0)
        except (TypeError, ValueError): rt = rc = 0
        if blank(p.get("review_sentiment")) and rt and rc >= 5:    # no site overview: fall back to the star rating
            p["review_sentiment"] = "Positive" if rt >= 4.3 else "Mixed" if rt >= 3.6 else "Negative"
            p["sentiment_source"] = "Star rating"
        elif blank(p.get("review_sentiment")) and 0 < rc < 5: p["review_sentiment"], p["sentiment_source"] = "Too few ratings", "Star rating"
        if blank(p.get("image")) and p.get("images"): p["image"] = p["images"][0]
        if level >= 2 or "size" in add:                            # size: site attribute, else the variant shown, else the name
            vn = [v for v in (p.get("variant_names") or []) if parse_size(v)[0] and not (re.search(r"\d\s?[cm]m\b", v, re.I) and parse_size(p.get("name"))[0])]   # not the dimensions of the box
            if not blank(p.get("size")): p.setdefault("size_source", "Site attribute")
            elif len(vn) == 1: p["size"], p["size_source"] = parse_size(vn[0])[0], "Variant"
            else:
                sz, pk = parse_size(p.get("name"))
                if sz: p["size"], p["size_source"] = sz, "Product name"
                elif vn: p["size"], p["size_source"] = " / ".join(dict.fromkeys(parse_size(v)[0] for v in vn)), "Variants (several sizes)"
                else: p["size"], p["size_source"] = "Not stated", "None found" if p.get("_read") else "None found (product page not read)"
            sz, pk = parse_size(p.get("name"))
            if pk and blank(p.get("pack_count")): p["pack_count"] = pk
            if blank(p.get("pack_count")): p["pack_count"] = 1                # the name names no multi-pack
    if meta.get("simple_unread"):                                  # products whose page was not read keep the Simple columns only
        detail_keys = {k for k, _, lv, *_ in PRODUCTS if lv > 1 and k not in add or k == "gtin"}
        for p in prods.values():
            p["detail"] = "Detailed" if p.get("_read") else "Simple"
            if not p.get("_read"):
                for k in detail_keys: p.pop(k, None)
    plist = sorted(prods.values(), key=lambda p: (p["best_pos"] or 10**9, -(p["kw_n"] or 0)))
    for i, p in enumerate(plist, 1): p["n"] = i
    for h in hits:                                                 # carry product-level fields onto each hit row
        for k in ("group", "seller_type", "image_count", "video_count", "enhanced", "desc_chars", "brand", "name", "sold_recent", "availability", "delivery", "promotions", "rating", "review_count"):
            pv = prods[h["_pid"]].get(k)
            if blank(h.get(k)) and not missing(pv): h[k] = pv

    has = lambda key, rows=plist: any(not blank(r.get(key)) for r in rows)
    def pick(spec):
        cols = []
        for key, head, lv, w, fmt in spec:
            if key == "EXTRAS": cols += [(k, hd, 1, 16, None) for k, hd in extras]; continue
            if key in drop or (lv > level and key not in add): continue
            if key in ("group", "group_basis", "detail") and not has(key): continue
            cols.append((key, head.replace("{G}", G), lv, w, fmt))
        return cols
    pcols, hcols = pick(PRODUCTS), pick(HITS)
    pl = {k: CL(i) for i, (k, *_) in enumerate(pcols, 1)}; hl = {k: CL(i) for i, (k, *_) in enumerate(hcols, 1)}
    for i, p in enumerate(plist, 2):
        if "discount" in pl and not blank(p.get("price")):
            p["discount"] = f'=IF(OR({pl["original_price"]}{i}="",{pl["original_price"]}{i}=0),0,1-{pl["price"]}{i}/{pl["original_price"]}{i})'

    # --- Summary: formulas over Keyword Hits / Products, so re-tagging a row updates the totals
    groups = meta.get("groups") or sorted({p["group"] for p in plist if not blank(p.get("group"))}) if has("group") else []
    scols = [("keyword", "Keyword / listing", 1, 30, None), ("site_total", "Results shown by site", 1, 13, "#,##0"),
             ("tiles", "Tiles collected", 1, 11, "#,##0"), ("spons", "Sponsored", 1, 11, "#,##0"),
             ("org", "Organic", 1, 10, "#,##0"), ("pct_spons", "% sponsored", 1, 10, "0%")]
    scols += [("g:" + g, g, 1, 9, "#,##0") for g in groups]
    scols += [("avg_price", f'Avg price ({meta.get("currency", "")})', 1, 11, "#,##0.00"),
              ("avg_rating", "Avg rating (rated products)", 1, 9, "0.00"), ("avg_reviews", "Avg # reviews", 1, 10, "#,##0")]
    if level >= 2:
        scols += [("avg_images", "Avg # images", 2, 9, "0.0"), ("pct_video", "% with video", 2, 9, "0%"),
                  ("pct_enh", "% with enhanced content", 2, 10, "0%"), ("pct_1p", "% 1P (sold by retailer)", 2, 10, "0%"),
                  ("avg_desc", "Avg description (chars)", 2, 11, "#,##0")]
    scols += [("note", "Note", 1, 70, None)]
    H = lambda k: f"'Keyword Hits'!{hl[k]}:{hl[k]}"; Pc = lambda k: f"Products!{pl[k]}:{pl[k]}"
    def srow(r, label, kind):
        kw = f'{H("keyword")},$A{r},' if kind == "kw" else ""
        ref, lets, has_f = (Pc, pl, has) if kind == "uniq" else (H, hl, lambda k: has(k, hits))
        n = f"$C{r}"
        cnt = lambda k, crit: (f'=COUNTIFS({kw}{ref(k)},"{crit}")' if kw else f'=COUNTIF({ref(k)},"{crit}")') if k in lets and has_f(k) else None
        def avg(k, rated=False):                                   # rated: only products with at least one rating
            if k not in lets or not has_f(k): return None
            extra = f',{ref("review_count")},">0"' if rated and "review_count" in lets else ""
            crit = (kw[:-1] + extra) if kw else extra[1:]
            return f'=IFERROR(AVERAGEIFS({ref(k)},{crit}),"")' if crit else f'=IFERROR(AVERAGE({ref(k)}),"")'
        def pct(k, crit, rest):                                    # share among rows that have a value, so unread products don't dilute it
            if not cnt(k, crit): return None
            a, b = cnt(k, crit)[1:], cnt(k, rest)[1:]
            return f'=IF({a}+{b}=0,"",{a}/({a}+{b}))'
        row = {"keyword": label,
               "tiles": f'=COUNTIF({H("keyword")},$A{r})' if kind == "kw" else f'=COUNTA({H("keyword")})-1' if kind == "all" else f'=COUNT({Pc("n")})',
               "spons": cnt("placement", "Sponsored"), "org": cnt("placement", "Organic"),
               "pct_spons": f'=IF({n}=0,"",$D{r}/{n})', "avg_price": avg("price"), "avg_rating": avg("rating", True),
               "avg_reviews": avg("review_count"), "avg_images": avg("image_count"), "pct_video": pct("video_count", ">0", "0"),
               "pct_enh": pct("enhanced", "Yes", "No"), "pct_1p": pct("seller_type", "1P", "3P"), "avg_desc": avg("desc_chars")}
        for g in groups: row["g:" + g] = cnt("group", g.replace('"', '""'))
        return row
    srows = []
    for i, kw in enumerate(kw_order, 2):
        q = next((q for q in queries if q["keyword"] == kw), {})
        srows.append({**srow(i, kw, "kw"), "site_total": q.get("site_total"), "note": q.get("note")})
    if len(kw_order) > 1:
        r = len(srows) + 2
        srows.append({**srow(r, "All keywords (tiles)", "all"), "note": "Counts every tile, so a product found by several keywords counts more than once."})
        srows.append({**srow(r + 1, "Unique products", "uniq"), "note": "Each product once. Products that appeared both as an ad and organically are 'Both' and in neither the Sponsored nor the Organic count."})

    wb = Workbook(); wb.remove(wb.active)
    sheet(wb, "Summary", scols, srows)
    sheet(wb, "Products", pcols, plist, links=("url",))
    sheet(wb, "Keyword Hits", hcols, hits, links=("url",))
    if level >= 4:                                                 # long-form detail, one row per item
        base = [("n", "Product #", 4, 9, "0"), ("name", "Product name", 4, 44, None)]
        def detail(title, cols, key, to_row):
            rows = [{"n": p["n"], "name": p.get("name"), **to_row(x, j)} for p in plist for j, x in enumerate(p.get(key) or [], 1)]
            if rows: sheet(wb, title, base + cols, rows, freeze="A2")
        detail("Variants", [("v_" + k, "Variant " + k.replace("_", " "), 4, 18, None) for k in ("id", "name", "price", "original_price", "availability", "stock_qty", "url")], "variants", lambda v, j: {"v_" + k: x for k, x in v.items()})
        media = [{"n": p["n"], "name": p.get("name"), "type": t, "position": j, "source": (x.get("type") if isinstance(x, dict) else None), "media_url": (x.get("url") if isinstance(x, dict) else x)}
                 for p in plist for t, key in (("Image", "images"), ("Video", "videos")) for j, x in enumerate(p.get(key) or [], 1)]
        if media: sheet(wb, "Media", base + [("type", "Type", 4, 9, None), ("position", "Position", 4, 9, "0"), ("source", "Source", 4, 16, None), ("media_url", "URL", 4, 80, None)], media, freeze="A2")
        detail("Sections", [("section", "Section", 4, 26, None), ("text", "Text", 4, 110, None)], "sections", lambda s, j: {"section": s.get("name"), "text": s.get("text")})
        detail("Specs", [("attribute", "Attribute", 4, 30, None), ("value", "Value", 4, 60, None)], "specs", lambda s, j: {"attribute": s[0], "value": s[1]})

    # --- Notes: scope, definitions, coverage, caveats
    nu, ns, nb = len(plist), sum(p["placement"] == "Sponsored" for p in plist), sum(p["placement"] == "Both" for p in plist)
    SOMETIMES = {"original_price", "unit_price", "stock_qty", "sold_total", "group", "group_basis", "image", "url", "offer_low", "offer_count"}   # sites show these only for some products
    audit = []
    for k, head, *_ in pcols:
        if k in ("n", "discount", "currency", "best_org", "best_page", "positions", "kw_matched", "kw_n", "best_pos", "placement", "n_spons", "n_org") or k in SOMETIMES: continue
        gap = [p for p in plist if missing(p.get(k)) and (k in TILE or p.get("_read"))]
        if gap and len(gap) < nu: audit.append(f"{head}: blank on {len(gap)} of {nu} products, e.g. " + ", ".join(str(p.get("product_id")) for p in gap[:4]))
    rate = {head: round(100 * sum(not blank(p.get(k)) for p in plist) / max(nu, 1)) for k, head, *_ in pcols
            if k not in ("n", "kw_matched", "kw_n", "best_pos", "best_org", "positions", "placement", "best_page", "n_spons", "n_org", "discount", "currency", "product_id", "group_basis", "size_source")}
    cover = [f"{h} {r}%" for h, r in rate.items() if r]
    empty = list(dict.fromkeys(list(meta.get("not_published", [])) + [h for h, r in rate.items() if not r]))
    notes = [
     ("Source", f'{meta.get("retailer", "")} {meta.get("market", "")} ({meta.get("site", "")}); collected {meta.get("collected", "")}.'),
     ("Scope", f'{len(kw_order)} keyword(s)/listing(s); {meta.get("scope", "")}. Detail level: {level} - {LEVELS.get(level, "")}.'),
     ("Products", f"{len(hits)} result tiles; {nu} unique products ({ns} sponsored only, {nb} both sponsored and organic)."
                  + (f" Product pages read: {len(pdp)} of {nu}" + ("; the rest carry search-result data only." if len(pdp) < nu else ".") if level >= 2 else " Search results only; no product pages opened.")),
     ("Search position", "Tile position as a shopper sees it (1 = first), counting sponsored and organic tiles together. Organic rank counts organic tiles only; Ad slot counts sponsored tiles only."),
     ("Sponsored / Organic", "From the retailer's own ad label or result data on each tile. Products sheet: Sponsored = only ever seen as an ad, Organic = only organically, Both = seen as each. Ads are auctioned and change between visits."),
     ("Seller type (1P / 3P)", "1P = sold by the retailer itself; 3P = sold by a marketplace seller. Official store badge marks a brand's own or authorised store."),
     ("Enhanced content", "Brand-built rich content below the standard description (e.g. Amazon A+, brand story, image or video modules)."),
     ("# videos", "Videos in the product page gallery and enhanced content."),
     ("Units sold", "The retailer's own sales counters, copied as shown; the period and rounding are the retailer's (for example '4K+ bought in past month')."),
     ("Size and pack count", "Size (as stated) is the volume, weight or count of one unit; Pack count is how many units the listing sells together. Size source says whether they come from a site attribute or were read from the product name."),
     ("Delivery and promotions", "Delivery (as shown) is the delivery promise on the listing for this session's address. Promotions (as shown) are offers attached to the listing, such as coupons, multi-buy deals and vouchers; Listing badges are the retailer's merchandising labels."),
     ("Review sentiment", "Review summary is the retailer's own AI-generated overview of customer reviews where it shows one. Review sentiment (Positive / Mixed / Negative) is judged from that overview where there is one, otherwise from the star rating when there are at least 5 reviews (4.3+ Positive, 3.6-4.2 Mixed, lower Negative). Sentiment source says which."),
     ("Blank cells and 'None shown'", "'None shown' means the page was checked and shows nothing for that product (no promotion, no review overview). 0 means a real zero, such as no ratings yet; Avg rating counts only products with ratings. A blank cell means the retailer does not publish that value: always blank columns are listed under 'Not published'; Original price, Unit price and Stock qty are blank when the listing shows no struck-through price, no per-unit price or no stock number."),
     ("Brand", "Brand source says where each brand comes from: the site's brand field; the product name (a brand the site gives for other products in this run, a [maker] tag, or a brand read from the name and checked by hand); or the seller's name when it appears in the product name. 'Unbranded' means neither the site nor the name gives one. Spellings are unified across the run (e.g. KERASTASE and Kerastase)."),
     ("Coverage", "Share of products with a value: " + "; ".join(cover) + "."),
    ]
    if empty: notes.append(("Not published", "Not shown by this retailer, or not found, for any product in this run (columns kept so every workbook has the same layout): " + ", ".join(empty) + "."))
    fails = run.get("failures") or meta.get("failures") or []
    if fails: notes.append(("Failed pages", f"{len(fails)} product page(s) could not be read; those rows carry listing data only: " + "; ".join(f"{u} ({why})" for u, why in fails[:50])))
    notes.append(("Terms", "Public catalogue data, collected at a polite pace in your own browser session. Many retailers' terms restrict automated collection."))
    for label, text in meta.get("notes", []):                      # the run's own notes replace or extend the defaults
        i = next((i for i, (l, _) in enumerate(notes) if l == label), None)
        if i is None: notes.insert(len(notes) - 1, (label, text))
        else: notes[i] = (label, text)
    ws = wb.create_sheet("Notes"); ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 24, 120
    for r, (label, text) in enumerate(notes, 1):
        a, b = ws.cell(r, 1, label), ws.cell(r, 2, clean(text)); a.font, b.font = BOLD, FONT
        a.alignment = Alignment(vertical="top"); b.alignment = Alignment(wrap_text=True, vertical="top")
    wb.calculation.fullCalcOnLoad = True
    slug = lambda s: re.sub(r"[^\w-]+", "-", str(s), flags=re.U).strip("-")
    label = meta.get("label") or (kw_order[0] if len(kw_order) == 1 else f"{len(kw_order)}-keywords")
    path = os.path.join(outdir, f'{slug(meta.get("retailer", "store"))}_{slug(meta.get("market", ""))}_{slug(label)}_{meta.get("collected", "")}.xlsx')
    wb.save(path)
    return path, {"tiles": len(hits), "unique_products": nu, "sheets": wb.sheetnames, "coverage": cover, "blank_audit": audit,
                  "brand_review": brand_review}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("-o", default=".")
    a = ap.parse_args(); path, info = build(json.load(open(a.run, encoding="utf-8")), a.o)
    print(json.dumps({"file": path, **info}, ensure_ascii=False, indent=1))
