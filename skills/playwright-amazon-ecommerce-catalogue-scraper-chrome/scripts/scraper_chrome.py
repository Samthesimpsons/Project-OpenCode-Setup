#!/usr/bin/env python3
"""Open Windows Chrome in its "Scraper" profile, from WSL.
  scraper_chrome.py --check   print the Scraper profile folder, or exit 1 with the reason
  scraper_chrome.py <args>    run chrome.exe --profile-directory=<Scraper folder> <args>
playwright-cli runs the second form (PLAYWRIGHT_MCP_EXECUTABLE_PATH) with the connect URL of the Playwright extension.
Guard: the extension must be in the Scraper profile and in no other profile. Then a connection can reach only the
Scraper profile, and a run can never delete the Amazon cookies or change the Amazon settings of the user's own profiles."""
import json, os, subprocess, sys

PROFILE_NAME = "Scraper"
EXTENSION_ID = "mmlmfjhmonkocbjadbfplnigmagldckm"  # Playwright Extension in the Chrome Web Store
CHROME = "/mnt/c/Program Files/Google/Chrome/Application/chrome.exe"


def user_data_dir():
    win = subprocess.run(["cmd.exe", "/c", "echo %LOCALAPPDATA%"], cwd="/mnt/c", capture_output=True, text=True, check=True).stdout.strip()
    return subprocess.run(["wslpath", win], capture_output=True, text=True, check=True).stdout.strip() + "/Google/Chrome/User Data"


def scraper_profile():
    if not os.path.isfile(CHROME):
        sys.exit(f"Chrome is not at {CHROME}.")
    ud = user_data_dir()
    names = {d: p.get("name") for d, p in json.load(open(os.path.join(ud, "Local State"), encoding="utf-8"))["profile"]["info_cache"].items()}
    scraper = [d for d, n in names.items() if n == PROFILE_NAME]
    if len(scraper) != 1:
        sys.exit(f'Chrome must have exactly one profile named "{PROFILE_NAME}". It has {len(scraper)}.')
    with_ext = [d for d in names if os.path.isdir(os.path.join(ud, d, "Extensions", EXTENSION_ID))]
    if with_ext != scraper:
        found = ", ".join(f'"{names[d]}"' for d in with_ext) or "no profile"
        sys.exit(f'The Playwright extension must be in the "{PROFILE_NAME}" profile only. It is in: {found}.')
    return scraper[0]


if __name__ == "__main__":
    folder = scraper_profile()
    if sys.argv[1:] == ["--check"]:
        print(folder)
    else:
        os.execv(CHROME, [CHROME, f"--profile-directory={folder}", *sys.argv[1:]])
