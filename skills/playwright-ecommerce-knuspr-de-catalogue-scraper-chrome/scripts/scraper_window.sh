#!/usr/bin/env bash
# Opens Chrome in the Scraper profile in a new window. playwright-cli runs it (PLAYWRIGHT_MCP_EXECUTABLE_PATH) with the connect URL.
# A new window keeps the tab of another running scrape visible. Chrome slows the timers of hidden tabs.
exec python3 ~/.config/opencode/skills/playwright-amazon-ecommerce-catalogue-scraper-chrome/scripts/scraper_chrome.py --new-window "$@"
