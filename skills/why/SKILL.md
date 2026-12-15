---
name: why
description: Explain why code has its current shape from the historical record (commits, PR discussions, issues, design docs), not from the code alone. Use for "why does X work this way", "why did we pick Y", design rationale, regressions, and postmortems. For how code runs, investigate the code instead.
---

# Why

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

Answer from the record, not from the code. Read the commits and PR discussions that introduced the target and each later change. Use other sources when that trail is thin.

## Steps

1. Find the commits that introduced and changed the target.
   - `git log -S '<symbol>' --oneline` finds commits that add or remove a string.
   - `git log -L '<start>,<end>:<file>'` follows a line range through history.
   - `git blame -w -C <file>` names the last commit for each line. Then run `git show <sha>`.
   - `git log --follow -- <file>` follows a file across renames.
2. Read each commit message in full. Note PR and issue numbers in the messages.
3. Read the PR discussions and review threads. If `gh` is installed, use `gh pr view <number> --comments`. Otherwise use the GitHub web page or API for the PR.
4. If the trail is thin, read linked issues, design docs, ADRs, changelogs, and code comments near the target.

## Reply

- Cite what the authors wrote, with the commit SHA or PR number.
- Mark your own inferences as inferences.
- Say what the record does not answer.
