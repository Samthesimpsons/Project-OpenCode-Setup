---
name: merge-catalogue-workbooks
description: Merge the keyword workbooks of the playwright-amazon-ecommerce-catalogue-scraper-chrome (Amazon US) or playwright-ecommerce-walmart-us-catalogue-scraper-chrome (Walmart) skill (one Excel file per keyword) into one standard workbook with Summary, Products, Keyword Hits, Brands and Notes. Use when a keyword-by-keyword scrape is done or stopped, or when the user asks to merge, combine or join keyword workbooks into one Excel file.
---

# Merge catalogue workbooks

**Input:** a folder (or a list of files) of keyword workbooks from the `playwright-amazon-ecommerce-catalogue-scraper-chrome` (Amazon US) or `playwright-ecommerce-walmart-us-catalogue-scraper-chrome` (Walmart) skill. Both skills use the same builder, so the steps are the same. Do not merge Amazon and Walmart workbooks into one workbook. Amazon.de workbooks have no `_data` sheet and already hold all keywords, so this skill does not apply to them.
**Output:** one `.xlsx` file in the same standard layout. The merge writes no other files and does not change the keyword workbooks.

Each keyword workbook has a hidden sheet `_data` with the data that built it: tiles, product pages, brand fixes, notes and settings. The merge joins these data and builds the workbook again with the scraper's own builder. Thus everything that spans keywords is calculated again: unique products, keywords matched, best position, the Brands sheet "All keywords" rows and the brand ranks. The merge does not open a browser or contact a site.

## Steps

1. Find the run folder. List the keywords that have a workbook:
   `uv run --no-project --with openpyxl python3 <scraper skill directory>/scripts/workbook_data.py done "<run folder>"`
   The scraper skill directory is `~/.config/opencode/skills/playwright-amazon-ecommerce-catalogue-scraper-chrome`. Compare the list with the user's keywords. Tell the user which keywords have no workbook.
2. Merge into the same folder:
   `uv run --no-project --with openpyxl python3 <scraper skill directory>/scripts/workbook_data.py merge "<run folder>" "<run folder>" --label "<label>"`
   - Label: the department, the keyword count and the scope, for example `HairCare-12-keywords-Top300-ship-to-IL` (Amazon) or `Confectionery-12-keywords-Top300-ZIP-95829` (Walmart). The file name is `<Retailer>_<Market>_<label>_<last collection date>.xlsx`.
   - A merged workbook is never an input, so you can merge again in the same folder after more keywords finish.
   - When two workbooks have the same keyword, the newer one wins. `replaced_keywords` names them.
3. Read the printed checks and act on each one:
   - `brand_spellings`: one brand with spellings that differ only in spaces, for example `["Shea Moisture", "SheaMoisture"]`. Choose one spelling (the one in Amazon's Brands filter, or the brand's own spelling). Merge again with `--rename "SheaMoisture=Shea Moisture"` (one `--rename` per spelling). A group can contain a name from the Brands filter that no product uses; the rename then changes nothing in the sheets.
   - `brand_fix_conflicts`: one product with two different hand-read brands in two keyword workbooks (`[product_id, older, newer]`). The newer one is used. Tell the user, or fix the older keyword workbook (see "Change a keyword workbook").
   - `brand_review`: products that stay "Unbranded" because the name does not show a brand. The keyword runs reviewed them already. Report the count.
   - `blank_audit`: columns that are blank for some products. Report the main ones in the wrap-up.
4. The Summary uses formulas. The merge opens the file in the user's Excel, which calculates them and saves the results. In the printed output, the last line of `excel` must be `saved with values`, and each sheet must have 0 error cells. After an `ERROR`, the merged workbook has no formula results, and Protected View, previews and phone apps show the Summary as 0 or empty. Then run:
   `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$(wslpath -w <scraper skill directory>/scripts/save_values.ps1)" "$(wslpath -w "<merged workbook>")"`
5. Open the merged workbook once and check the first rows of Summary, Products and Brands.
6. Give the user the full path of the merged workbook, the keywords in it, the tiles and unique products, and the caveats (keywords with no workbook, replaced keywords, renamed brands).

## Change a keyword workbook

Use this only when a keyword workbook needs a fix, for example a brand that is wrong.
1. Work in a temporary folder: `W=$(mktemp -d)`.
2. `workbook_data.py extract "<keyword workbook>" "$W/run.json"`.
3. Change `$W/run.json` (for example `meta.brand_fixes`).
4. Build again into the run folder, and keep the old file time. The merge puts the keywords in the order of their collection date, then of their file time. All keywords of one day have the same date. Thus a new file time moves the keyword to the end of the merged workbook. Use one shell command:
   ```bash
   T=$(stat -c %Y "<keyword workbook>") && uv run --no-project --with openpyxl python3 <scraper skill directory>/scripts/build_workbook.py "$W/run.json" -o "<run folder>" && touch -d "@$T" "<keyword workbook>"
   ```
   The same label and date give the same file name, so the new file replaces the old one.
5. `rm -rf "$W"`, then merge again.
