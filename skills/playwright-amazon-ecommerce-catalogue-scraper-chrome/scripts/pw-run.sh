#!/usr/bin/env bash
# pw-run.sh — run a JavaScript file in the current page of a playwright-cli session and print its last value.
# Usage: pw-run.sh <session> <file.js>
# playwright-cli eval takes one expression only, so the file goes through run-code + page.evaluate.
set -euo pipefail
session=${1:?usage: pw-run.sh <session> <file.js>}
file=${2:?usage: pw-run.sh <session> <file.js>}
tmp=$(mktemp --suffix=.js); trap 'rm -f "$tmp"' EXIT
node -e 'const fs=require("fs");fs.writeFileSync(process.argv[2],"async page => await page.evaluate("+JSON.stringify(fs.readFileSync(process.argv[1],"utf8"))+")")' "$file" "$tmp"
playwright-cli -s="$session" --raw run-code --filename="$tmp"
