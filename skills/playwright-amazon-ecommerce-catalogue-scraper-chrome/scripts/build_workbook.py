#!/usr/bin/env python3
"""Standard e-commerce scrape workbook.  Usage: python3 build_workbook.py run.json [-o OUTDIR]
Sheets: Summary | Products | Keyword Hits | Brands (when meta.focus_brands is set) | Notes | _data (hidden: this run.json, so
workbooks can be merged later with scripts/workbook_data.py; A1 is the marker, A2 onwards hold gzip + base64 in parts of 32,000 characters)"""
import json, re, os, argparse, base64, gzip, subprocess
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as CL

# key, header, width, number format
PRODUCTS = [
 ("n", "#", 5, "0"), ("brand", "Brand", 18, None), ("brand_source", "Brand source", 14, None),
 ("brand_group", "Brand group", 16, None), ("focus_brand", "Focus brand / line", 18, None), ("name", "Product name", 50, None),
 ("group", "{G}", 14, None), ("group_basis", "{G} basis", 34, None),
 ("category", "Category path", 36, None),
 ("size", "Size (as stated)", 14, None), ("pack_count", "Pack count", 8, "0"), ("size_source", "Size source", 14, None),
 ("kw_matched", "Keywords matched", 30, None), ("kw_n", "# keywords matched", 10, "0"),
 ("best_pos", "Best search position", 10, "0"), ("best_page", "Results page (best position)", 10, "0"),
 ("best_org", "Best organic rank", 10, "0"),
 ("positions", "Search positions (keyword #position, S = sponsored)", 44, None),
 ("placement", "Sponsored / Organic", 12, None),
 ("n_spons", "# sponsored appearances", 11, "0"), ("n_org", "# organic appearances", 11, "0"),
 ("price", "Price", 11, "#,##0.00"), ("original_price", "Original price", 11, "#,##0.00"),
 ("discount", "Discount %", 10, "0.0%"), ("currency", "Currency", 9, None),
 ("unit_price", "Unit price (as shown)", 18, None),
 ("promotions", "Promotions (as shown)", 36, None), ("badges", "Listing badges", 22, None),
 ("rating", "Rating", 8, "0.0#"), ("review_count", "# reviews", 10, "#,##0"),
 ("sold_recent", "Units sold, recent (as shown)", 14, None),
 ("review_sentiment", "Review sentiment", 12, None),
 ("review_summary", "Review summary (site AI overview)", 60, None),
 ("sentiment_source", "Sentiment source", 18, None),
 ("availability", "Availability", 13, None), ("stock_qty", "Stock qty", 9, "#,##0"),
 ("delivery", "Delivery (as shown)", 36, None), ("ships_from", "Ships from", 12, None),
 ("fulfilment", "Fulfilled by", 16, None),
 ("seller", "Seller", 24, None), ("seller_type", "Seller type (1P / 3P)", 10, None),
 ("variant_count", "# variants", 9, "0"),
 ("image_count", "# images", 9, "0"), ("video_count", "# videos", 9, "0"),
 ("enhanced", "Enhanced content", 10, None),
 ("desc_chars", "Description (chars)", 11, "#,##0"),
 ("product_id", "Product ID", 16, None), ("url", "URL", 46, None), ("image", "Main image", 30, None),
]
HITS = [
 ("keyword", "Keyword / listing", 30, None), ("position", "Search position", 10, "0"),
 ("page", "Results page", 9, "0"), ("placement", "Sponsored / Organic", 12, None),
 ("ad_slot", "Ad slot", 8, "0"), ("organic_rank", "Organic rank", 9, "0"),
 ("brand", "Brand", 18, None), ("brand_group", "Brand group", 16, None), ("focus_brand", "Focus brand / line", 18, None),
 ("name", "Product name", 50, None), ("group", "{G}", 14, None),
 ("price", "Price", 11, "#,##0.00"), ("rating", "Rating", 8, "0.0#"),
 ("review_count", "# reviews", 10, "#,##0"), ("sold_recent", "Units sold, recent (as shown)", 14, None),
 ("availability", "Availability", 13, None), ("delivery", "Delivery (as shown)", 30, None),
 ("promotions", "Promotions (as shown)", 30, None), ("seller_type", "Seller type (1P / 3P)", 10, None),
 ("image_count", "# images", 9, "0"), ("video_count", "# videos", 9, "0"),
 ("enhanced", "Enhanced content", 10, None), ("desc_chars", "Description (chars)", 11, "#,##0"),
 ("product_id", "Product ID", 16, None), ("url", "URL", 46, None),
]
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
PACK = r"(?:pack|set|bundle|box|case) of (\d{1,3})\b|\b(\d{1,3})\s?-?\s?(?:pack|pk)\b|\b(\d{1,3})\s?[x\u00d7]\s?(?=\d)|[x\u00d7]\s?(\d{1,3})\b(?!\s?[a-z])"
def parse_size(name):
    """Size and pack count as written in a product name: '2 x 350ml' -> ('350ml', 2); '85g (Pack of 3)' -> ('85g', 3)."""
    s = str(name or ""); m = re.search(PACK, s, re.I); pack = int(next(g for g in m.groups() if g)) if m else None
    m = re.search(r"(\d+(?:[.,]\d+)?)\s?-?\s?(?:soft )?" + UNIT + r"\b", s, re.I)
    return (re.sub(r"\s+", " ", m.group(0)).strip() if m else None), pack

NO_BRAND = re.compile(r"^(no ?brand|nobrand|generic|unbranded|oem|none|n/?a|-)$", re.I)
GENERIC = set("official store shop sale promo new hot free bundle pack set of best bestseller seller deal offer limited time top value big "
              "mix match small medium large mini size sizes buy get gift the and for with".split())   # product words, never a brand
def fname(e): return e.split("|")[0].lstrip("=")                    # display name of a focus-list entry "Name|alias|=Alias"
def fold(s):
    import unicodedata
    s = re.sub(r"['\u2018\u2019`\u00b4]", "", str(s))                # L'Oreal and L\u2019Oreal fold the same
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()
def leading_brands(names):
    """Brand-like opening words shared by 2+ product names in the run (e.g. 'Kerastase', "L'Oreal Professionnel"). Words common
    across the whole run (over 6% of names, such as 'shampoo' or 'freeze') are product words, not brands."""
    import collections
    heads = [fold(n).split() for n in names]; df = collections.Counter(w for h in heads for w in set(h))
    late = collections.Counter(w for h in heads for w in set(h[2:]) if w not in h[:2])                # seen away from the start
    ok = lambda w: not re.search(r"\d", w) and w not in GENERIC and (df[w] <= max(2, 0.06 * len(heads)) or late[w] <= 0.2 * df[w])
    seen = collections.Counter(" ".join(h[:k]) for h in heads for k in (1, 2) if len(h) >= k and all(ok(w) for w in h[:k]))
    return {k for k, c in seen.items() if c >= 2 and len(k) >= 3}

def brand_from_name(name, known):
    """Brand read from the start of the product name, when the site gives that brand for another product in this run.
    Opening words shared by several products are only suggestions (see leading_brands), for Claude to review."""
    fh = " " + fold(name) + " "
    for k in sorted(known, key=len, reverse=True):
        if k and fh.startswith(" " + k + " "): return known[k], "Product name (brand known from site)"
    return None, None

def sheet(wb, title, cols, rows, freeze="B2", links=()):
    ws = wb.create_sheet(title)
    for c, (_, head, width, _) in enumerate(cols, 1):
        cell = ws.cell(1, c, head); cell.font, cell.fill = HEAD, FILL
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[CL(c)].width = width
    ws.row_dimensions[1].height = 42
    for r, row in enumerate(rows, 2):
        for c, (key, _, _, fmt) in enumerate(cols, 1):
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

def save_values(path):
    """openpyxl writes formulas without results. Excel calculates them and saves the file. Returns the lines of save_values.ps1, or the error."""
    win = lambda p: subprocess.run(["wslpath", "-w", p], capture_output=True, text=True, check=True).stdout.strip()
    try: r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", win(os.path.join(os.path.dirname(os.path.abspath(__file__)), "save_values.ps1")), win(os.path.abspath(path))],
                            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=600)
    except (OSError, subprocess.SubprocessError) as e: return [f"ERROR: the file has no formula results: {e}"]
    out = (r.stdout + r.stderr).replace("\r", "").strip().split("\n")
    return out if out[-1] == "saved with values" else ["ERROR: the file has no formula results"] + out

def build(run, outdir="."):
    raw = json.dumps(run, ensure_ascii=False)                     # before the build changes the hits; goes to the hidden _data sheet
    meta, queries, hits, pdp = run.get("meta", {}), run.get("queries", []), run.get("hits", []), run.get("products", {})
    G = meta.get("group_label") or "Group"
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

    # --- brand: never blank. Site value, else read from the name, else "Unbranded"; one spelling per brand across the run
    forms = {}
    for p in prods.values():
        b0 = p.get("brand")
        if not blank(b0) and NO_BRAND.match(str(b0).strip()): p["_site_no_brand"] = True; p["brand"] = None
        elif not blank(b0): forms.setdefault(fold(b0), []).append(str(b0).strip())
    for b0 in list(meta.get("known_brands") or []) + [fname(e) for es in (meta.get("focus_brands") or {}).values() for e in es]:
        if not blank(b0) and not NO_BRAND.match(str(b0).strip()): forms.setdefault(fold(b0), []).append(str(b0).strip())   # site's brand filter and the focus list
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
            b1, src = brand_from_name(p.get("name"), canon)
            p["brand"], p["brand_source"] = (b1, src) if b1 else ("Unbranded", "Site says no brand" if p.get("_site_no_brand")
                                                                  else "None found" if p.get("_read") else "None found (product page not read)")
            if b1: p["brand"] = canon.get(fold(b1), b1)
            else:
                fh = " " + fold(p.get("name")) + " "
                sug = next((k for k in sorted(repeated, key=len) if fh.startswith(" " + k + " ")), None)
                brand_review.append({"product_id": p.get("product_id"), "name": str(p.get("name"))[:90], "seller": p.get("seller"), "suggestion": sug})
    focus, parents = meta.get("focus_brands") or {}, {fold(x) for x in meta.get("focus_parents", [])}
    def focus_match(brand, name):                                  # (brand group, focus brand or line); list entries are "Name|alias|alias"
        b = "" if blank(brand) or brand == "Unbranded" else fold(brand); n = fold(name)
        def found(hay, g, is_brand=False):                         # [(position, -length, name)], earliest and then longest match first
            out = []                                               # "=Alias" matches only a whole brand field, never a product name ("=Extra")
            for e in focus[g]:
                for a in e.split("|"):
                    if a.startswith("="):
                        if is_brand and fold(a[1:]) == hay: out.append((0, -len(hay), fname(e)))
                    elif (" " + fold(a) + " ") in " " + hay + " ": out.append(((" " + hay + " ").find(" " + fold(a) + " "), -len(fold(a)), fname(e)))
            return sorted(out)
        grp = next((g for g in focus if b and found(b, g, True)), None)
        if not grp and (not b or b in parents): grp = next((g for g in focus if found(n, g)), None)   # no brand, or only a parent brand: read the name
        if not grp: return "Other brands", None
        lines = [c for *_, c in found(n, grp) if (" " + fold(c) + " ") not in " " + b + " "]   # a line named in the product name ("BC Bonacure") beats the brand
        return grp, (lines[0] if lines else (found(b, grp, True) or found(n, grp))[0][-1])
    if focus:
        for p in prods.values(): p["brand_group"], p["focus_brand"] = focus_match(p.get("brand"), p.get("name"))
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
            if missing(p.get("review_summary")) and "review_summary" in published: p["review_summary"] = ""
            if blank(p.get("review_sentiment")): p["review_sentiment"], p["sentiment_source"] = "No ratings", "Star rating"
        try: rt, rc = float(p.get("rating") or 0), float(p.get("review_count") or 0)
        except (TypeError, ValueError): rt = rc = 0
        if blank(p.get("review_sentiment")) and rt and rc >= 5:    # no site overview: fall back to the star rating
            p["review_sentiment"] = "Positive" if rt >= 4.3 else "Mixed" if rt >= 3.6 else "Negative"
            p["sentiment_source"] = "Star rating"
        elif blank(p.get("review_sentiment")) and 0 < rc < 5: p["review_sentiment"], p["sentiment_source"] = "Too few ratings", "Star rating"
        vn = [v for v in (p.get("variant_names") or []) if parse_size(v)[0]]   # size: site attribute, else the variant shown, else the name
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
    plist = sorted(prods.values(), key=lambda p: (p["best_pos"] or 10**9, -(p["kw_n"] or 0)))
    for i, p in enumerate(plist, 1): p["n"] = i
    for h in hits:                                                 # carry product-level fields onto each hit row
        for k in ("group", "seller_type", "image_count", "video_count", "enhanced", "desc_chars", "brand", "brand_group", "focus_brand", "name", "sold_recent", "availability", "delivery", "promotions", "rating", "review_count"):
            pv = prods[h["_pid"]].get(k)
            if blank(h.get(k)) and not missing(pv): h[k] = pv

    has = lambda key, rows=plist: any(not blank(r.get(key)) for r in rows)
    def pick(spec):                                                # the group and focus columns only when the run fills them
        return [(key, head.replace("{G}", G), w, fmt) for key, head, w, fmt in spec
                if key not in ("group", "group_basis", "brand_group", "focus_brand") or has(key)]
    pcols, hcols = pick(PRODUCTS), pick(HITS)
    pl = {k: CL(i) for i, (k, *_) in enumerate(pcols, 1)}; hl = {k: CL(i) for i, (k, *_) in enumerate(hcols, 1)}
    for i, p in enumerate(plist, 2):
        if "discount" in pl and not blank(p.get("price")):
            p["discount"] = f'=IF(OR({pl["original_price"]}{i}="",{pl["original_price"]}{i}=0),0,1-{pl["price"]}{i}/{pl["original_price"]}{i})'

    # --- Summary: formulas over Keyword Hits / Products, so re-tagging a row updates the totals
    groups = meta.get("groups") or sorted({p["group"] for p in plist if not blank(p.get("group"))}) if has("group") else []
    scols = [("keyword", "Keyword / listing", 30, None), ("site_total", "Results shown by site", 13, "#,##0"),
             ("tiles", "Tiles collected", 11, "#,##0"), ("spons", "Sponsored", 11, "#,##0"),
             ("org", "Organic", 10, "#,##0"), ("pct_spons", "% sponsored", 10, "0%")]
    scols += [("g:" + g, g, 9, "#,##0") for g in groups]
    bgroups = (list(focus) + ["Other brands"]) if focus else []
    scols += [("bg:" + g, g + " tiles", 10, "#,##0") for g in bgroups]
    scols += [("avg_price", f'Avg price ({meta.get("currency", "")})', 11, "#,##0.00"),
              ("avg_rating", "Avg rating (rated products)", 9, "0.00"), ("avg_reviews", "Avg # reviews", 10, "#,##0")]
    scols += [("avg_images", "Avg # images", 9, "0.0"), ("pct_video", "% with video", 9, "0%"),
              ("pct_enh", "% with enhanced content", 10, "0%"), ("pct_1p", "% 1P (sold by retailer)", 10, "0%"),
              ("avg_desc", "Avg description (chars)", 11, "#,##0")]
    scols += [("note", "Note", 70, None)]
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
        for g in bgroups: row["bg:" + g] = cnt("brand_group", g.replace('"', '""'))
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
    if focus:                                                      # Brands: every brand per keyword (tiles, share, rank); price, content and assortment for focus brands
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
        def mean(xs): ys = [x for x in xs if num(x)]; return sum(ys) / len(ys) if ys else None
        bcols = [("keyword", "Keyword / listing", 28, None), ("bkey", "Brand (focus brands by line)", 24, None), ("brand_group", "Brand group", 16, None),
                 ("rank", "Brand rank (by tiles)", 9, "0"), ("tiles", "Tiles", 8, "#,##0"), ("spons", "Sponsored", 9, "#,##0"), ("org", "Organic", 9, "#,##0"), ("share", "Share of tiles", 9, "0.0%"),
                 ("page1", "Tiles on page 1", 9, "#,##0"), ("best_pos", "Best search position", 10, "0"), ("best_page", "Results page (best position)", 10, "0"),
                 ("best_org", "Best organic rank", 9, "0"), ("avg_pos", "Avg search position", 9, "0.0"), ("uniq", "Unique products", 9, "#,##0"),
                 ("read", "Product pages read", 9, "#,##0"), ("avg_price", f'Avg price ({meta.get("currency", "")})', 11, "#,##0.00"),
                 ("min_price", "Min price", 10, "#,##0.00"), ("max_price", "Max price", 10, "#,##0.00"), ("avg_disc", "Avg discount %", 9, "0.0%"),
                 ("avg_rating", "Avg rating (rated products)", 9, "0.00"), ("avg_reviews", "Avg # reviews", 10, "#,##0"),
                 ("avg_images", "Avg # images", 9, "0.0"), ("avg_videos", "Avg # videos", 9, "0.0"), ("pct_enh", "% with enhanced content", 10, "0%"),
                 ("avg_desc", "Avg description (chars)", 11, "#,##0"), ("variants", "# variants (total)", 10, "#,##0")]
        bcols += [("g:" + g, g + " (products)", 10, "#,##0") for g in groups]
        brows = []
        for kw in kw_order + (["All keywords"] if len(kw_order) > 1 else []):
            hs = [h for h in hits if kw == "All keywords" or h["keyword"] == kw]; by = {}
            for h in hs: p = prods[h["_pid"]]; by.setdefault(p.get("focus_brand") or p.get("brand"), []).append(h)
            counts = [len(v) for k, v in by.items() if k != "Unbranded"]   # rank among brands; brands with the same tile count share a rank
            for key, bh in sorted(by.items(), key=lambda x: (-len(x[1]), str(x[0]))):
                ps = [prods[i] for i in dict.fromkeys(h["_pid"] for h in bh)]; rd = [p for p in ps if p.get("_read")]
                best, grp = min(bh, key=lambda h: h["position"]), ps[0].get("brand_group")
                r = {"keyword": kw, "bkey": key, "brand_group": grp, "rank": None if key == "Unbranded" else 1 + sum(c > len(bh) for c in counts), "tiles": len(bh), "spons": sum(h["placement"] == "Sponsored" for h in bh),
                     "org": sum(h["placement"] == "Organic" for h in bh), "share": len(bh) / len(hs), "page1": sum(h.get("page") == 1 for h in bh),
                     "best_pos": best["position"], "best_page": best.get("page"), "best_org": min((h["organic_rank"] for h in bh if h["placement"] == "Organic"), default=None),
                     "avg_pos": mean([h["position"] for h in bh]), "uniq": len(ps)}
                if grp != "Other brands":
                    prices, enh = [p["price"] for p in ps if num(p.get("price"))], [p["enhanced"] for p in rd if p.get("enhanced") is not None]
                    r.update(read=len(rd), avg_price=mean(prices), min_price=min(prices, default=None), max_price=max(prices, default=None),
                             avg_disc=mean([1 - p["price"] / p["original_price"] for p in ps if num(p.get("price")) and num(p.get("original_price")) and p["original_price"] > 0]),
                             avg_rating=mean([p.get("rating") for p in ps if num(p.get("review_count")) and p["review_count"] > 0]), avg_reviews=mean([p.get("review_count") for p in ps]),
                             avg_images=mean([p.get("image_count") for p in rd]), avg_videos=mean([p.get("video_count") for p in rd]),
                             pct_enh=sum(v is True or v == "Yes" for v in enh) / len(enh) if enh else None, avg_desc=mean([p.get("desc_chars") for p in rd]),
                             variants=sum(p.get("variant_count") or 0 for p in rd) if rd else None)
                    for g in groups: r["g:" + g] = sum(p.get("group") == g for p in ps)
                brows.append(r)
        sheet(wb, "Brands", bcols, brows, freeze="C2")
    # --- Notes: scope, definitions, coverage, caveats
    nu, ns, nb = len(plist), sum(p["placement"] == "Sponsored" for p in plist), sum(p["placement"] == "Both" for p in plist)
    SOMETIMES = {"original_price", "unit_price", "stock_qty", "group", "group_basis", "image", "url", "focus_brand"}   # sites show these only for some products
    audit = []
    for k, head, *_ in pcols:
        if k in ("n", "discount", "currency", "best_org", "best_page", "positions", "kw_matched", "kw_n", "best_pos", "placement", "n_spons", "n_org") or k in SOMETIMES: continue
        elig = [p for p in plist if k in TILE or p.get("_read")]  # products whose source (tile or product page) can give this field
        gap = [p for p in elig if missing(p.get(k))]
        if gap and len(gap) < len(elig): audit.append(f"{head}: blank on {len(gap)} of {len(elig)} products, e.g. " + ", ".join(str(p.get("product_id")) for p in gap[:4]))
    rate = {head: round(100 * sum(not blank(p.get(k)) for p in plist) / max(nu, 1)) for k, head, *_ in pcols
            if k not in ("n", "kw_matched", "kw_n", "best_pos", "best_org", "positions", "placement", "best_page", "n_spons", "n_org", "discount", "currency", "product_id", "group_basis", "size_source")}
    cover = [f"{h} {r}%" for h, r in rate.items() if r]
    empty = list(dict.fromkeys(list(meta.get("not_published", [])) + [h for h, r in rate.items() if not r]))
    notes = [
     ("Source", f'{meta.get("retailer", "")} {meta.get("market", "")} ({meta.get("site", "")}); collected {meta.get("collected", "")}.'),
     ("Scope", f'{len(kw_order)} keyword(s)/listing(s); {meta.get("scope", "")}.'),
     ("Products", f"{len(hits)} result tiles; {nu} unique products ({ns} sponsored only, {nb} both sponsored and organic)."
                  + f" Product pages read: {len(pdp)} of {nu}" + ("; the rest carry search-result data only." if len(pdp) < nu else ".")),
     ("Search position", "Tile position as a shopper sees it (1 = first), counting sponsored and organic tiles together. Organic rank counts organic tiles only; Ad slot counts sponsored tiles only."),
     ("Sponsored / Organic", "From the retailer's own ad label or result data on each tile. Products sheet: Sponsored = only ever seen as an ad, Organic = only organically, Both = seen as each. Ads are auctioned and change between visits."),
     ("Seller type (1P / 3P)", "1P = sold by the retailer itself; 3P = sold by a marketplace seller."),
     ("Enhanced content", "Brand-built rich content below the standard description (e.g. Amazon A+, brand story, image or video modules)."),
     ("# videos", "Videos in the product page gallery and enhanced content."),
     ("Units sold", "The retailer's own sales counters, copied as shown; the period and rounding are the retailer's (for example '4K+ bought in past month')."),
     ("Size and pack count", "Size (as stated) is the volume, weight or count of one unit; Pack count is how many units the listing sells together. Size source says whether they come from a site attribute or were read from the product name."),
     ("Delivery and promotions", "Delivery (as shown) is the delivery promise on the listing for this session's address. Promotions (as shown) are offers attached to the listing, such as coupons, multi-buy deals and vouchers; Listing badges are the retailer's merchandising labels."),
     ("Review sentiment", "Review summary is the retailer's own AI-generated overview of customer reviews where it shows one. Review sentiment (Positive / Mixed / Negative) is judged from that overview where there is one, otherwise from the star rating when there are at least 5 reviews (4.3+ Positive, 3.6-4.2 Mixed, lower Negative). Sentiment source says which."),
     ("Blank cells and 'None shown'", "'None shown' means the page was checked and shows nothing for that product (no promotion, no review overview). 0 means a real zero, such as no ratings yet; Avg rating counts only products with ratings. A blank cell means the retailer does not publish that value: always blank columns are listed under 'Not published'; Original price, Unit price and Stock qty are blank when the listing shows no struck-through price, no per-unit price or no stock number."),
     ("Brand", "Brand source says where each brand comes from: the site's brand field, or the product name (a brand that the site gives for other products in this run, or a brand read from the name and checked by hand). 'Unbranded' means neither the site nor the name gives one. Spellings are unified across the run (e.g. KERASTASE and Kerastase)."),
     ("Coverage", "Share of products with a value: " + "; ".join(cover) + "."),
    ]
    if empty: notes.append(("Not published", "Not shown by this retailer, or not found, for any product in this run (columns kept so every workbook has the same layout): " + ", ".join(empty) + "."))
    fails = run.get("failures") or meta.get("failures") or []
    if fails: notes.append(("Failed pages", f"{len(fails)} product page(s) could not be read; those rows carry listing data only: " + "; ".join(f"{u} ({why})" for u, why in fails[:50])))
    if focus:
        notes.append(("Brand group", "Focus brands from the run's list: " + "; ".join(g + ": " + ", ".join(fname(e) for e in es) for g, es in focus.items())
                      + ". A product belongs to a group when its brand matches the list or, when the site gives no brand or only a parent brand (" + ", ".join(meta.get("focus_parents", []))
                      + "), when its name contains a listed name. Focus brand / line names the listed brand or line; a line named in the product name (such as BC Bonacure) wins over the umbrella brand. Every other brand is 'Other brands'."))
        notes.append(("Brands sheet", "One row per brand for each keyword, plus 'All keywords' when there are several: tiles, share of the keyword's tiles, page and rank. Brand rank (by tiles) is the brand's place among all brands by tile count (1 = most tiles); brands with the same count share a rank, and 'Unbranded' has none. Focus brands are split by line. Price, rating and review columns use every product of the brand; image, video, enhanced-content, description and variant columns use the product pages read. Price and content columns are filled for focus brands only. Values are fixed when the workbook is built."))
    notes.append(("Data sheet", "A hidden sheet '_data' holds the collected data of this workbook. It lets workbooks of single keywords be merged into one workbook."))
    notes.append(("Terms", "Public catalogue data, collected at a polite pace in your own browser session. Many retailers' terms restrict automated collection."))
    for label, text in meta.get("notes", []):                      # the run's own notes replace or extend the defaults
        i = next((i for i, (l, _) in enumerate(notes) if l == label), None)
        if i is None: notes.insert(len(notes) - 1, (label, text))
        else: notes[i] = (label, text)
    ws = wb.create_sheet("Notes"); ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 24, 120
    for r, (label, text) in enumerate(notes, 1):
        a, b = ws.cell(r, 1, label), ws.cell(r, 2, clean(text)); a.font, b.font = BOLD, FONT
        a.alignment = Alignment(vertical="top"); b.alignment = Alignment(wrap_text=True, vertical="top")
    z = base64.b64encode(gzip.compress(raw.encode("utf-8"))).decode("ascii")
    ws = wb.create_sheet("_data"); ws.sheet_state = "hidden"; ws["A1"] = "ECX run data 1"
    for i in range(0, len(z), 32000): ws.cell(2 + i // 32000, 1, z[i:i + 32000])   # an Excel cell holds at most 32,767 characters
    wb.calculation.fullCalcOnLoad = True
    slug = lambda s: re.sub(r"[^\w-]+", "-", str(s), flags=re.U).strip("-")
    label = meta.get("label") or (kw_order[0] if len(kw_order) == 1 else f"{len(kw_order)}-keywords")
    path = os.path.join(outdir, f'{slug(meta.get("retailer", "store"))}_{slug(meta.get("market", ""))}_{slug(label)}_{meta.get("collected", "")}.xlsx')
    wb.save(path + ".part"); excel = save_values(path + ".part"); os.replace(path + ".part", path)   # readers list *.xlsx only, so another lane never opens a half-written file
    return path, {"tiles": len(hits), "unique_products": nu, "sheets": wb.sheetnames, "coverage": cover, "blank_audit": audit,
                  "brand_review": brand_review, "excel": excel}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("-o", default=".")
    a = ap.parse_args(); path, info = build(json.load(open(a.run, encoding="utf-8")), a.o)
    print(json.dumps({"file": path, **info}, ensure_ascii=False, indent=1))
