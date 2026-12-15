"""List the products whose brand the builder read from the name with a Brands-filter name.

Usage: uv run --no-project --with openpyxl python3 site_brands.py <workbook.xlsx>
Prints each brand, its product count, and the product ID and name of each product.
A Brands-filter name can also be a common phrase (for example "Tea Tree"). Then generic names get it too.
"""
import collections
import sys

import openpyxl

rows = openpyxl.load_workbook(sys.argv[1], read_only=True)["Products"].iter_rows(values_only=True)
h = next(rows)
b, s, i, n = (h.index(c) for c in ("Brand", "Brand source", "Product ID", "Product name"))
found = collections.defaultdict(list)
for r in rows:
    if r[s] == "Product name (brand known from site)": found[r[b]].append(f"{r[i]}  {str(r[n])[:70]}")
for k in sorted(found, key=str.casefold):
    print(f"{k} ({len(found[k])}):", *found[k], sep="\n    ")
