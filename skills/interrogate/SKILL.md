---
name: interrogate
description: Adversarial review of a change or design. Parallel adversaries try to break it, and a finding survives only when a run proves it. Reports findings and does not apply fixes. Use before you ship a contested design or a high-risk diff, or for /interrogate, "adversarial review", "stress test this", or "tear this apart". Differs from /code-review because every kept finding has a command and its output.
---

# Interrogate

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

Adversaries try to break a change or a design. A finding survives only when a run proves it. Report the findings. Do not apply fixes.

## 1. Frame

- **Scope:** what the user names. Otherwise, the branch diff from its merge base with the default branch, plus the working tree.
- **Intent:** restate what the change must do, from the user's message, the commits, and the PR description. If the intent is unclear, ask the user.

## 2. Fan out

1. If the scope has uncommitted changes, save them: `git diff HEAD > <scratchpad>/scope.patch`.
2. Create 2 or 3 worktrees with `tools.opencode.worktree_create` in Code Mode, one for each adversary. Then start the adversaries in parallel with the `subagent` tool and `agent: "general"`. Put the adversary's worktree directory in its brief, and tell it to run and change files only there. Remove the worktrees with `tools.opencode.worktree_remove` after step 3.
3. Give each adversary a different attack focus:
   - Correctness: edge cases, empty and large inputs, wrong values.
   - State and failure: error paths, retries, concurrency, partial failure.
   - Contracts: callers, data formats, config, integration with other code.
4. Optional: use a different `model` for each adversary for more varied findings.
5. Give each adversary the scope, the intent, its focus, and this brief:

> If a patch path is given, run `git apply <path>` first. Break this change. Prove each finding with a run against the real code: a failing test, a repro script, or command output that shows the wrong behavior. For a design or plan, run a prototype or probe the current tree. Keep repros in your own worktree. Report each finding with a title, the exact command, the output that it printed, and the output that the intent requires. Leave out anything that you did not run. That includes style, naming, structure, and risks that need a future change to matter. No findings is a valid result.

## 3. Verify

- Run each finding's command again yourself.
- Keep a finding when the output shows the failure and the failure breaks the intent. Drop the rest.
- Merge findings that share a root cause.
- Keep every verified finding from every adversary. Adversaries find different failures.

## 4. Reply

- **Intent:** the restatement.
- **Findings:** for each verified finding, the command, its output, how it breaks the intent, and which adversaries found it. Write "no verified findings" when none survive.
- **Dropped:** for each adversary, the count of dropped findings and the reason.
