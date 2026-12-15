---
name: doc-drift
description: Find and fix drift between the docs of a git repository and its code after a change. Apply the technical-writing style to each doc line that changes. Use when the doc-drift Stop hook asks for it. Use after a change to commands, flags, files, outputs, defaults, or behavior. Use for "/doc-drift", "check the docs", "are the docs up to date", or "docs drift".
argument-hint: "[GIT REF]"
---

# Doc drift

Docs drift when the code changes and the docs keep the old facts. This skill compares the changed files with the docs, fixes each stale or missing fact, and records the review. A Stop hook asks for this skill at the end of each turn in which files changed.

The script is `~/.config/opencode/skills/doc-drift/scripts/drift_state.py`. Below, `drift` means `python3 ~/.config/opencode/skills/doc-drift/scripts/drift_state.py`.

## 1. Get the scope

1. Run `drift changes` from the repository. With a REF argument, run `drift changes <REF>`, for example `drift changes HEAD~3`.
   - Without REF, the scope is the changes since the last review. Before the first review, the scope is the changes since HEAD.
   - The output gives the base tree, the working tree, and the changed files.
2. Read the diff of each changed file: `git diff <base tree> <working tree> -- <file>`.
3. If no change can affect a doc, go to step 5. Examples: only tests, lock files, generated files, or formatting.

## 2. Find the docs

Docs are files that a person or an agent reads to use or change the project:

- `README*`, `docs/`, `CONTRIBUTING*`, and other Markdown files outside vendored and generated folders.
- Agent instructions: `CLAUDE.md`, `AGENTS.md`, `.claude/skills/**`, `.claude/agents/*.md`, `.opencode/skills/**`, `.opencode/agents/*.md`, and `.github/` templates.
- Help text that changed code prints, for example CLI `--help` lines. Follow the product's copy rules for these strings.

Do not edit records of the past: past `CHANGELOG` entries, dated logs, decision records, and research notes. Add a new entry only when the repository adds one for each change.

## 3. Check

For each changed file, list the facts that the change adds, removes, or renames. Facts are things that a user or an agent depends on:

- Commands, flags, options, config keys, and environment variables.
- File names, folder names, and outputs.
- Defaults, limits, counts, steps, and behavior that a user sees.

For each fact:

1. Search the docs for the old value and the new value, for example with `grep -rn`.
2. Give it one class:
   - Stale: a doc gives the old fact.
   - Missing: a doc lists items of the same kind, but not the new one.
   - Wrong: a doc contradicts the code.
   - OK.
3. Check the counts, trees, and tables that the change makes untrue.

A doc that changed in the scope gets the same check against the code, and a style check.

## 4. Fix

- Load the `technical-writing` skill before the first edit. The user's own writing rules (for example in `AGENTS.md`) win over it.
- Edit only the lines that drift. Add lines for missing facts where the doc lists items of the same kind. Do not restructure a doc.
- Apply the technical-writing style to each line that you write. Also apply it to each doc line that changed in the scope. Do not restyle other lines.
- When a doc and the code disagree and the intent is not clear, do not guess. Ask the user which one is right. A code bug is not a doc fix.
- Verify each fix:
  - Search again for each old value.
  - Run each command that you document, if it is fast and read-only, for example `--help`.
  - Run the repository checks that cover the docs, if any.

## 5. Record and report

1. After the last edit, run `drift mark`. The hook then stays quiet until files change again.
2. Commit only when the user or the repository rules ask for commits. When the code change is not committed yet, put the doc fixes in the same commit.
3. Report in 1 to 5 lines. Give each drift and its fix (`file:line`), and each open question. With no drift, write "No drift" and the scope.

## The hook

- The OpenCode plugin `~/.config/opencode/plugins/doc-drift-stop.js` runs `drift hook` each time a session becomes idle. The hook reads the folder of the session. When files in that git repository changed since the last review, the hook blocks the stop once. Then it asks for this skill.
- It does not block again in the same stop, and it never blocks on its own error.
- To turn it off in one repository, run `git config claude.docdrift off`.
- The state is the tree hash in `<git dir>/claude-doc-drift`. Git does not commit it. Ignored files do not count.
