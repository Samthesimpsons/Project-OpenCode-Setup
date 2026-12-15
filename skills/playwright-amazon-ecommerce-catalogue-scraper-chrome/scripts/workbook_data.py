#!/usr/bin/env python3
"""Read and merge the hidden '_data' sheet that build_workbook.py writes into every workbook (the run.json of that workbook).
Run with openpyxl:  uv run --no-project --with openpyxl python3 workbook_data.py <command> ...

  done    <dir>                   keywords that already have a workbook in <dir>, one per line (resume a run)
  skip    <dir> <skip.js>         write skip.js: window.SKIP = product IDs whose page a workbook in <dir> already read
  prepare <run.json> <dir>        add to run.json what the workbooks in <dir> already have for its tiles: product pages,
                                  brand_fixes, known_brands
  extract <in.xlsx> <run.json>    write the run.json of one workbook (to change and build it again)
  merge   <out_dir> <in>... [--label L] [--rename OLD=NEW ...]
                                  one workbook from keyword workbooks (files or folders), built with build_workbook.py.
                                  A merged workbook is never an input. A keyword in two inputs: the newer one wins.
"""
import argparse, base64, glob, gzip, json, os, re, sys, unicodedata
import openpyxl
import build_workbook

MARK = "ECX run data 1"


def read(path):
    """The run.json in a workbook's _data sheet, or None when the workbook has none."""
    wb = openpyxl.load_workbook(path, read_only=True)
    if "_data" not in wb.sheetnames: return None
    rows = [r[0] for r in wb["_data"].iter_rows(values_only=True)]
    if not rows or rows[0] != MARK: return None
    return json.loads(gzip.decompress(base64.b64decode("".join(x for x in rows[1:] if x))))


def keyword_runs(paths):
    """[(path, run)] for the keyword workbooks among files and folders, oldest first. Merged workbooks and files without data are left out."""
    files = []
    for p in paths:
        files += sorted(glob.glob(os.path.join(p, "*.xlsx"))) if os.path.isdir(p) else [p]
    out = []
    for f in files:
        if os.path.basename(f).startswith("~$"): continue                  # Excel lock file
        r = read(f)
        if r is None: print(f"left out (no _data sheet): {f}", file=sys.stderr)
        elif not r.get("meta", {}).get("merged_from"): out.append((f, r))
    return sorted(out, key=lambda x: (x[1].get("meta", {}).get("collected", ""), os.path.getmtime(x[0])))


def keywords(run): return [q["keyword"] for q in run.get("queries", [])]


def skip_ids(folder):
    return sorted({pid for _, r in keyword_runs([folder]) for pid in r.get("products", {})})


def prepare(run, folder):
    """Add earlier product pages, brand fixes and Brands-filter names for this run's tiles. This run's own values win."""
    pids, mine, meta = {str(h["product_id"]) for h in run["hits"]}, set(keywords(run)), run.setdefault("meta", {})
    fixes, known, added = meta.setdefault("brand_fixes", {}), meta.setdefault("known_brands", []), 0
    for _, r in keyword_runs([folder]):
        if set(keywords(r)) & mine: continue                                 # an older workbook of this same keyword
        for pid, rec in r.get("products", {}).items():
            if pid in pids and pid not in run["products"]: run["products"][pid] = rec; added += 1
        for pid, b in r.get("meta", {}).get("brand_fixes", {}).items():
            if pid in pids: fixes.setdefault(pid, b)
        known += [b for b in r.get("meta", {}).get("known_brands", []) if b not in known]
    return added


def fold(s):
    """The builder's brand key: case, accents and punctuation do not count, so the builder already shows these forms as one brand."""
    s = unicodedata.normalize("NFKD", re.sub(r"['‘’`´]", "", str(s))).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def merge(runs, label=None, rename=None):
    """One run from keyword runs (oldest first). A newer run of the same keyword replaces the older one."""
    rename = rename or {}
    out = {"meta": json.loads(json.dumps(runs[-1][1]["meta"])), "queries": [], "hits": [], "products": {}, "failures": []}
    m = out["meta"]; m["brand_fixes"], m["known_brands"], notes = {}, [], {}
    replaced, conflicts, dates = [], [], {}
    for path, r in runs:
        kws, rm = keywords(r), r.get("meta", {})
        old = [k for k in kws if any(q["keyword"] == k for q in out["queries"])]
        if old:
            replaced += old
            out["queries"] = [q for q in out["queries"] if q["keyword"] not in kws]
            out["hits"] = [h for h in out["hits"] if h["keyword"] not in kws]
        out["queries"] += r.get("queries", []); out["hits"] += r.get("hits", []); out["failures"] += r.get("failures", [])
        out["products"].update(r.get("products", {}))
        for pid, b in rm.get("brand_fixes", {}).items():
            if m["brand_fixes"].get(pid, b) != b: conflicts.append([pid, m["brand_fixes"][pid], b])
            m["brand_fixes"][pid] = b
        m["known_brands"] += [b for b in rm.get("known_brands", []) if b not in m["known_brands"]]
        for k in kws: dates[k] = rm.get("collected", "")
        for lab, text in rm.get("notes", []): notes.setdefault(lab, {}).setdefault(text, []).extend(kws)
    live, tiles = {q["keyword"] for q in out["queries"]}, {str(h["product_id"]) for h in out["hits"]}
    out["products"] = {k: v for k, v in out["products"].items() if k in tiles}   # the builder lists every product, so drop ones with no tile
    m["notes"] = []
    for lab, texts in notes.items():                                         # one note per label; differing texts keep their keywords
        texts = {t: [k for k in ks if k in live] for t, ks in texts.items()}
        texts = {t: ks for t, ks in texts.items() if ks}
        if len(texts) == 1: m["notes"].append([lab, next(iter(texts))])
        elif texts: m["notes"].append([lab, " | ".join(", ".join(dict.fromkeys(ks)) + ": " + t for t, ks in texts.items())])
    days = sorted({d for k, d in dates.items() if k in live and d})
    if len(days) > 1:
        m["notes"].append(["Collected", "Each keyword has its own collection date: " + "; ".join(f"{k} {dates[k]}" for k in keywords(out)) + "."])
    if days: m["collected"] = days[-1]
    m["label"] = label or f"{len(out['queries'])}-keywords"
    m["merged_from"] = [os.path.basename(p) for p, _ in runs]
    if rename:                                                               # one spelling for a brand across keywords
        m["brand_fixes"] = {k: rename.get(v, v) for k, v in m["brand_fixes"].items()}
        m["known_brands"] = list(dict.fromkeys(rename.get(b, b) for b in m["known_brands"]))
        for rec in list(out["hits"]) + list(out["products"].values()):
            if rec.get("brand") in rename: rec["brand"] = rename[rec["brand"]]
    names = set(m["brand_fixes"].values()) | set(m["known_brands"]) | {x.get("brand") for x in out["hits"] + list(out["products"].values()) if x.get("brand")}
    groups = {}                                                              # spellings that differ only in spaces, for example "Shea Moisture" / "SheaMoisture"
    for b in names: groups.setdefault(fold(b).replace(" ", ""), set()).add(b)
    spellings = sorted(sorted(g) for g in groups.values() if len({fold(b) for b in g}) > 1)
    return out, {"replaced_keywords": replaced, "brand_fix_conflicts": conflicts, "brand_spellings": spellings}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("done"); s.add_argument("dir")
    s = sub.add_parser("skip"); s.add_argument("dir"); s.add_argument("js")
    s = sub.add_parser("prepare"); s.add_argument("run"); s.add_argument("dir")
    s = sub.add_parser("extract"); s.add_argument("xlsx"); s.add_argument("run")
    s = sub.add_parser("merge"); s.add_argument("out"); s.add_argument("inputs", nargs="+"); s.add_argument("--label")
    s.add_argument("--rename", action="append", default=[], help="OLD=NEW brand spelling")
    a = ap.parse_args()
    if a.cmd == "done":
        for _, r in keyword_runs([a.dir]): print("\n".join(keywords(r)))
    elif a.cmd == "skip":
        ids = skip_ids(a.dir)
        open(a.js, "w", encoding="utf-8").write(f"window.SKIP = new Set({json.dumps(ids)}); 'skip loaded: {len(ids)}'\n"); print(len(ids), "product IDs to skip")
    elif a.cmd == "prepare":
        run = json.load(open(a.run, encoding="utf-8")); n = prepare(run, a.dir)
        json.dump(run, open(a.run, "w", encoding="utf-8"), ensure_ascii=False); print(n, "product pages added from earlier keyword workbooks")
    elif a.cmd == "extract":
        r = read(a.xlsx)
        if r is None: sys.exit(f"no _data sheet in {a.xlsx}")
        json.dump(r, open(a.run, "w", encoding="utf-8"), ensure_ascii=False); print("wrote", a.run)
    else:
        runs = keyword_runs(a.inputs)
        if not runs: sys.exit("no keyword workbooks with a _data sheet in: " + " ".join(a.inputs))
        run, report = merge(runs, a.label, dict(x.split("=", 1) for x in a.rename))
        os.makedirs(a.out, exist_ok=True); path, info = build_workbook.build(run, a.out)
        print(json.dumps({"file": path, "keywords": keywords(run), "inputs": len(runs), "tiles": info["tiles"], "unique_products": info["unique_products"],
                          "brand_review": info["brand_review"], "blank_audit": info["blank_audit"], "excel": info["excel"], **report}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
