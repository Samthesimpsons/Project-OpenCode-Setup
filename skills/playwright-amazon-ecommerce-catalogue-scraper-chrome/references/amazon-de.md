# Scrape amazon.de

**Input:** keywords, one per line. Optional: brands for a detail scrape.
**Output:** one Excel workbook for all keywords, with the sheets `Summary`, `Products`, `Keyword Hits` and `Notes`.

- **Simple scrape (default):** the search results only.
- **Detail scrape (on request):** also the product pages of the brands that the user names. All other products keep their simple data. The column `Scrape detail` shows "Detailed" or "Simple".

The run uses one tab in the "Scraper" profile of the user's Windows Chrome, in the `playwright-cli` session `amd1`. Every request runs in that tab as a same-origin `fetch` with the session cookies. Prices, ads and ranks depend on that session. Thus never request Amazon pages with curl, WebFetch, Python or another browser. Load the `playwright-cli` skill before the first browser command.

Three names apply below:
- `<skill>` is the base directory of this skill.
- `<work>` is the work folder of the run.
- `<user>` is the Windows user folder, as in `/mnt/c/Users/<user>`.

## Fixed settings

Change a setting only when the user asks.

| Setting | Value |
|---|---|
| Location, language, currency | 10115 Berlin, German, EUR, guest session. `ZIP` in `de/run.py` holds the postal code. |
| Department | All departments. One keyword can have its own department (step 1). |
| Scope | The top 300 places of each keyword, ads included. This is 5 pages of 60 places. |
| Pace of the jobs | One lane. About 30 s between results pages and 60 s between product pages, each ±30% at random. For the few test pages of steps 3 and 6, wait 15 s between pages. |
| Time | 3 minutes for each keyword, and 62 s for each product page. On 2026-12-15, 445 product pages took 7 h 40 min with 0 failures. |
| Output folder | `/mnt/c/Users/<user>/Downloads/Natalie` |

## Files

| File in `de/` | Purpose |
|---|---|
| `run.py` | `setup`, `prescan`, `start`, `brands`, `details` and `watch`. Run it with no arguments to see the help. |
| `finish.py` | Joins the checkpoints, sets brands and notes, builds the workbook, lets Excel calculate it, and checks it against the raw data |
| `amazon-de-readers.js` | `listPage` reads a results page. `readDetail` reads a product page. Both stop the job when the location, the language or the currency is wrong. |
| `compare-live.js`, `compare-product.js` | Smoke tests for the two readers |
| `build_workbook.py` | Workbook builder for this workflow. `../scripts/build_workbook.py` is a different version for Amazon US and Walmart. |
| `brands.txt` | Brands and aliases to find in product names. The list now holds mostly Asian food brands. |
| `recalc.ps1` | Calculates and saves a workbook with Windows Excel |
| `scraper_window.sh` | Opens the Scraper profile in a new window, for the attach |

The workflow also uses `scraper_chrome.py`, `ecx.js`, `pw-run.sh` and `assemble.py` from `scripts/`.

## Steps

### 1. Keywords and work folder

1. Ask for the keywords, one per line. Keep each keyword exactly as the user types it.
2. If the user wants product-page details, ask for the brands.
3. Make a work folder in the project, for example `amazon-de/<topic>_<date>/`. Do not use a temporary folder: the checkpoints must survive a restart.
4. Write `keywords.txt` in it. To search one keyword in one department, add the department after `|`. The value is the `i=` part of the Amazon URL:
   ```
   Sojasauce
   Basis für Ramen | grocery
   ```

### 2. Attach

1. Run `python3 <skill>/scripts/scraper_chrome.py --check`. It must print the profile folder. If it prints a reason, give the reason and the "One-time setup by the user" section of `SKILL.md` to the user. In step 4 of that section, the site is `amazon.de`. Then stop.
2. Run `playwright-cli list`. If `amd1` exists, use it and skip the attach. If a job is running in it, `run.py` refuses the commands that change the page. Never touch another session, for example `ecs1` or `kfl1`: a different scrape can use it at the same time.
3. Tell the user: "Approve the connection in the Chrome Scraper window." Then attach:
   ```bash
   PLAYWRIGHT_MCP_EXECUTABLE_PATH=<skill>/de/scraper_window.sh timeout 300 playwright-cli -s=amd1 attach --extension=chrome
   ```
4. Give the window rules to the user:
   - Do not click, browse or close tabs in the Scraper windows. A closed tab ends the job.
   - If two scrapes run, put the windows side by side. Chrome slows the timers of a hidden or covered tab.
   - Keep the computer on mains power, and do not let it sleep.

Never run `playwright-cli -s=amd1 close`. Use `detach`.

### 3. Set up and test

1. Run `python3 <skill>/de/run.py setup`. It sets German, EUR and the postal code, and prints `session ok`. If the store is not open, Amazon shows a page with the button "Weiter shoppen" or a human check. Ask the user to click it in the window. If a cookie dialog is open, click **Ablehnen** (reject). Then run `setup` again.
2. Test the results-page reader on two keywords. Include one `&page=2`.
   ```bash
   playwright-cli -s=amd1 goto "https://www.amazon.de/s?k=<URL-encoded keyword>"
   for f in <skill>/scripts/ecx.js <skill>/de/amazon-de-readers.js <skill>/de/compare-live.js; do <skill>/scripts/pw-run.sh amd1 $f; done
   ```
   `organicDiffAt`, `fieldDiffs` and `noPriceButEuro` must be empty. If one is not empty, compare it with the page and fix `amazon-de-readers.js` before you continue. A reader fault that you find later costs a second read of the keywords.
3. Run `python3 <skill>/de/run.py prescan <work>`. It prints the result count, the pages and some product names for each keyword.
   - Read the names. If many do not fit the keyword, propose a department to the user.
   - Tell the user the time of the run, and which keywords have too few pages for the scope (60 places for each page).
   - Say once that Amazon's terms restrict automated collection, so the run uses a slow pace in the user's own browser.
   - Wait for an answer only when you propose a department. Otherwise continue.

### 4. Read the search results

```bash
python3 <skill>/de/run.py start <work>
setsid nohup python3 <skill>/de/run.py watch <work> >> <work>/watch.log 2>&1 < /dev/null &
```

For fewer places, add the number: `run.py start <work> 100`. A later `start` in the same work folder uses this number again. To get more places for complete keywords, use a new work folder.

`watch` runs outside OpenCode, so a restart does not stop it. It saves a checkpoint every 5 minutes. To wait for the end, run this as a background command. Start it after `watch`, not in the same batch of tool calls. The brackets in `[r]un.py` keep the command from finding itself:

```bash
while pgrep -f "[r]un.py watch <work>" > /dev/null; do sleep 20; done; tail -3 <work>/watch.log
```

The last line of the log says what happened:

| Last line | Action |
|---|---|
| `COMPLETE` | Go to step 5. |
| `TAB LOST` (in the line) | The tab was closed or changed. Run `start` and `watch` again. `start` skips the complete keywords. If `playwright-cli list` does not show `amd1`, attach first. |
| `NOT COMPLETE` | The line gives the keywords that are left and the reason. After `BLOCKED`, wait 10 minutes and run `setup`. If Amazon shows a check, the user must pass it first. After `session ok`, run `start` and `watch` again. After a second `BLOCKED`, stop. Tell the user, and offer a workbook of the complete keywords with `finish.py --partial`. |
| Any other text | The watch process failed, but the job in the tab can still run. Run `watch` again. |

Never solve a human check, and never use another way to get the page.

To change the department of a keyword later, change its line in `keywords.txt`. Then run `start` and `watch` again. They read only that keyword.

### 5. Build the workbook

```bash
PYTHONDONTWRITEBYTECODE=1 uv run --no-project --with openpyxl python3 <skill>/de/finish.py <work> "/mnt/c/Users/<user>/Downloads/Natalie" --label <Topic>-<n>-keywords-Top<places>-Berlin-10115
```

Read the report, fix what it shows, and run the command again:

| Line of the report | What to do |
|---|---|
| `Excel` | It must say "saved". After an error, tell the user that Excel calculates the formulas when the file opens. `check` then shows differences in the Summary, because the file has no calculated values. |
| `check against the raw data` | It must say "no differences". |
| `blank_audit` | It must say "no gaps". If not, open one of the products, and fix the reader if the page shows the value. |
| `full pages with no ads` | Amazon left the ads out of these pages. See "Amazon.de facts". Tell the user that the ad share of these keywords is too low. |
| `badge and promotion texts` | Each text must be a label or an offer that a shopper sees. On 2026-12-15 the cart counter "0 im Einkaufswagen" was in the badges by mistake. Correct the filter in `readTiles`. |
| `brand differs from the product page` | Most are resellers (the page says "Papa Vo", the product is Yamasa). Correct a wrong brand in `brand-fixes.txt`. |
| `no brand` | If a name shows a brand, add the brand to `de/brands.txt`. Leave generic names as "Unbranded". Do not open product pages only to find a brand. |

Rules for `de/brands.txt`: one brand per line, with aliases after `|`. `^` means "only at the start of the name", for a brand that is a common word, for example `^Lima`. `~` marks a reseller, which counts only when the name has no other brand.

`<work>/brand-fixes.txt` corrects single products, one `ASIN=Brand` per line. Example: a phone grip with a Kikkoman print is not a Kikkoman product.

Add `--note "Label=Text"` for anything that Amazon did during the run. The command keeps the earlier workbook as `<work>/previous-<date>.xlsx` before it replaces it. If Excel has the file open, the command stops: ask the user to close the file.

### 6. Read the product pages (only when the user asks)

1. Do steps 4 and 5 first. The product pages add columns to the same workbook.
2. Write `<work>/detail-brands.txt`, one brand per line, with the user's spelling first and aliases after `|`. Example: `Arche Naturküche|Arche`. Keep brands that have no product: the Notes sheet lists them as not found.
3. If the user writes "private labels" or "etc", look for more retailer brands in the results. Examples from 2026-12-15: by Amazon, Alnatura, METRO Chef. Tell the user which ones you add.
4. Run `python3 <skill>/de/run.py brands <work>`. It finds a brand only as whole words in the product name. Thus add an alias for a joined word, for example `Kölln|Köllnflocken`. Tell the user the number of products for each brand, the brands with no product, and the time. Then continue. The user can stop the run at any time.
5. Test the reader on two or three products of different brands. Include one product with no main price. Open `https://www.amazon.de/dp/<ASIN>` and run `ecx.js`, `amazon-de-readers.js` and `compare-product.js` with `pw-run.sh`, as in step 3. `diffs` must be empty.
6. Run `run.py details <work>`, then `run.py watch <work>` as in step 4, with its own log file. After `TAB LOST` or `NOT COMPLETE`, run both again: `details` skips the products that are done.
7. Run `finish.py` again with the same label.

### 7. End the run

1. Run `playwright-cli -s=amd1 detach`.
2. Report the full path of the file, the places, the unique products, the share of ads, and the keywords that end before 300 places. For a detail scrape, report also the products for each brand and the brands that were not found.
3. Report what was not collected. The Notes sheet has the list.

## Columns that the detail scrape adds

- **Seller:** seller, 1P or 3P, fulfilled by, number of other sellers.
- **Content:** images, videos, A+ content (type, images, text length), description length, bullet points, attributes, variants, size and pack count.
- **Reviews:** Amazon's review summary, the topics that customers praise and criticise, the share of each star level.
- **Product facts:** category path, GTIN, bestseller rank, country of origin, ingredients, brand on the product page.

On the `Products` sheet, the price of a detailed row comes from the product page. Stock, delivery, promotions, badges and units sold also come from the page, but the row keeps the search-result value when the page shows none. `Keyword Hits` keeps the values of the search results.

## Amazon.de facts

Amazon changes its pages, so the tests in step 3 check these facts. They were checked on 2026-12-14 and 2026-12-15 with food keywords.

- A full results page has 60 places: 48 organic and 12 ads. In the department `grocery` it has 33 places: 24 organic and 9 ads.
- Amazon changes the ads at each load. Some loads of page 2 and later pages have no ads. On 2026-12-14, 7 keywords were read a second time about one hour after the first read. Most pages after page 1 then had no ads. The cause is not known. Thus do not read a keyword twice without a reason, and keep the read that has the ads.
- The result count is for "Ergebnisse oder Vorschläge". The pages can hold more places than this count. The last places are then suggestions that fit the keyword less.
- Amazon matches parts of words. For "Basis für Ramen", all departments gave parts for RAM trucks and phone mounts. The average price was 49.22 EUR, and 15.95 EUR in the department `grocery`.
- Some products have no featured offer. The tile then shows "Keine hervorgehobenen Angebote verfügbar" and a lowest offer. The reader puts this offer in its own column and not in the price. The product page then shows no seller.
- The tiles have no brand line for most keywords. The brand line of a product page often names the reseller.
- Some sellers enter the dimensions of the box as the size, for example "19.8 x 5.8 x 25.4 cm" for a sauce. This was the case for 35 of 451 product pages. `finish.py` then takes the size from the product name.
- A product page can have a second price block for the subscription ("Spar-Abo"). Its struck-through "Einmaliger Preis" is not an earlier price.
- Store brands of other German retailers (for example REWE, K-Classic, Gut & Günstig) had no products in 16 soy-sauce keywords.

## Ground rules

The "Ground rules" of `SKILL.md` apply here too. The section "Blocked keyword" of `SKILL.md` is for Amazon US only.
