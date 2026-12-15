---
name: no-comments
description: Strip unnecessary code comments from a diff before review. A strict reviewer subagent deletes comments, flags code that needs a rename or reshape instead of a comment, and the main agent fixes the accepted flags. Use for /no-comments.
disable-model-invocation: true
---

# No comments

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

A comment that explains surprising code is a sign that the code must change. This skill removes such comments and fixes the code that needed them.

## Scope

Use the files or the diff that the user names. Otherwise, use the current diff against the default branch, plus the working tree.

## Steps

1. **Spawn the reviewer.** Spawn a `general-purpose` subagent. Give it the scope and the full text of `comment-reviewer.md` from this folder as its brief.
2. **Check its diff and report.** Reject each of these:
   - An edit to application code. The reviewer may change comments only.
   - A change outside the scope.
   - A deleted comment that matches an exception in `comment-reviewer.md`.
   - A `MUST KILL` flag with a false reason.
   Before you accept a deletion or a keep of an "IMPORTANT" or "do not remove" comment, trace the symbol that it names. If needed, use the `why` skill. If a keep is refuted or still unclear, delete the comment.
3. **Fix trivial flags directly.** Examples: delete a dead path, drop an unused parameter, use the real API. If a fix needs a new shape, sketch the shape once for all accepted flags.
4. **Fix root causes in scope.** Make the smallest root-cause fix. Remove each named workaround. If the root cause is outside the scope, make the smallest fix in scope and report the rest as open. Do not add symptom guards.
5. **Handle constraint comments.** Some comments say "do not remove", "do not change wording", or "talk to X before changing". Keep the ones about things that the project cannot change. For the others, offer the cheapest type, runtime check, test, or CI lint that enforces the constraint. Wait for the user's approval. If approved, add the check, then delete the comment. If not, delete the comment and report the constraint as open.
6. **Report:** the deletion count, restored comments, fixes, offered checks, added checks, and open work.
