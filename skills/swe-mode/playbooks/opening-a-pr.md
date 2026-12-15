# Opening a PR

Use this playbook only when the user asks for commits, a push, or a PR.

1. Work on a branch off the default branch. If you are on the default branch, create a branch first. Keep unrelated work out of it.
2. Make small, ordered commits as you work. Each commit must build and pass its check. Do not use `git rebase -i`.
3. Write each commit message with the `commit` skill: one Conventional Commits line, no body, no attribution.
4. PR title: `type(scope): subject`. Name a real symbol when one carries the change.
5. PR body: a briefing of 40 lines at most. Use these `##` headings in this order. Drop the empty ones.
   - `## Why`
   - `## What changed`
   - `## Scope`
   - `## Tradeoffs` (only the rejected alternatives that a reviewer would ask about)
   - `## Blast radius`
   - `## Verification`
6. Put evidence logs, long tables, and run histories in a file or a PR comment. Link to them from the body.
7. Open the PR as ready for review, not as a draft. If `gh` is installed, use `gh pr create`. Otherwise push the branch and give the user the compare URL.
