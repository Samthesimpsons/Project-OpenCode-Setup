---
name: correct
description: Find the mistakes that agents keep repeating in this repository and make each one impossible. Fix each class at the highest level that works (architecture, then types and lint, then tests, docs last), and prove each check fails on a real past mistake. Use for /correct.
disable-model-invocation: true
---

# Correct

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

The user keeps correcting agents in this repository for the same mistakes. Change the repository so that the next agent cannot make them.

Assume that every contributor is an agent. It sees only the files that it opened, it copies the nearest example, and it takes the shortest path that compiles. Design the repository so that a change that looks right from one file is right for the whole repository.

## 1. Find the mistake classes

Read the recent commits, reverts, review comments, `AGENTS.md` and `CLAUDE.md` files, and comments that explain workarounds. Group the mistakes into classes. A class counts when it happened twice.

## 2. Fix each class at the highest level that works

1. **Remove it with architecture.** Give each piece of state one owner and each task one supported way. Hide internals so that the wrong import fails. Replace lists that people sync by hand with one source of truth. Delete old ways and dead code that an agent can copy.
2. **Enforce it with types,** so that the bad state cannot be written. If bad code still compiles, add a lint or CI check. Make its error message name the file, type, or function to use instead. If the pattern is already common, fail only when a change adds more of it.
3. **Test the behavior.** Fix or delete any test that still passes when its behavior breaks, or that fails when only the internals change.
4. **Write docs or agent rules last,** and only for judgment calls. Nothing fails when an agent skips a doc.

## 3. Fix and prove

- Fix the most frequent classes now, with one commit for each class.
- Prove that each new check fails on a real past mistake.
- Run the same command locally and in CI.
- Put each exception on the offending line, with a reason, an expiry date, and a human's approval.

## 4. Keep the rule table

Keep a table in the project `AGENTS.md` (or `CLAUDE.md` when the project has no `AGENTS.md`) that pairs each rule with what enforces it.

- When the user corrects you, fix the mistake and add the rule.
- If the rule already exists and nothing enforces it, it is a repeat. Fix it at the highest level in the same change.
- Remove a rule when its mistake can no longer happen.

**Reply:** each class with its evidence, the level that you picked, and why a higher level did not work.
