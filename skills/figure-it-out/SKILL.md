---
name: figure-it-out
description: Design an auditable, phased plan for large work that no narrower playbook fits, such as a big migration, an ambitious multi-part change, or unattended work that a human reviews later. Scales rigor to the task, runs a hypothesis loop, and keeps a decision log. Use when a software task is large, multi-phase, cross-cutting, or runs unattended, when no swe-mode playbook fits, or for /figure-it-out.
---

# Figure it out

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

When no playbook fits, design one. The first deliverable is the workflow, before any code. The workflow is a list of phases. It scales rigor to the task and uses the scientific method. It leaves a decision trail that a human can audit later.

## Start

Make a todo list. Put the phases below in it. If the `swe-mode` skill is installed, read its `principles.md` first.

## Phase A: Frame

Learn the codebase first, then commit. Do not start until you can state:

- **Done:** a definition of done that a check can prove false (principle "Prove it works").
- **Scope:** rough units and effort, and the blockers that you found.
- **Rigor:** biased high. One-way decisions and a wide blast radius get more gates. Reversible, low-stakes steps get fewer. Rigor means gates and artifacts, not "try harder".

Present the framing and the tradeoffs before a long run. If requirements are unclear, ask now. Reversible implementation choices proceed without asking. A multi-hour run gets one checkpoint with the user.

## Phase B: Design the workflow

Break the work into small units that can land on their own. Do the riskiest unknown first. Build the checks and shared scaffolding before the features.

- Build the verification script before the work. Capture the baseline from the state before the change, so that each check reads "old value against new value".
- For a one-way design decision, sketch 2 or 3 shapes and compare them. Skip this for mechanical work whose shape is already clear.
- Decide what runs in parallel. Split only along clear seams. Give each worker its own worktree: create it with `tools.opencode.worktree_create` in Code Mode, put its directory in the brief, and tell the worker to change files only there. Remove it with `tools.opencode.worktree_remove` after the merge. Do not split too much.
- Write the phase list down. The human reviews that list.

Then run the design. Add its steps to the todo list between Phase C and Phase D. Run each step with the Phase C loop. Write a log row as each step lands.

## Phase C: Run the loop

Each unit is an experiment. State the hypothesis. Make the smallest change. Measure against the definition of done on the real artifact. Keep the change if it helped. Revert it if it did not. Verify each unit before you start the next.

- Inspect the artifact. Never trust a self-report. When a check passes too easily, suspect the check.
- Review delegated work yourself. If a worker games the check, reset it and tighten the brief. If the check itself is wrong, fix the check in its own change.
- A verdict is VERIFIED, NOT VERIFIED, or INCONCLUSIVE. INCONCLUSIVE is not a pass. Do not hide a negative result.

## Phase D: Keep the decision log

Keep one TSV file with one row per decision. Name it `decisions.tsv` in the work folder. Leave it out of git, unless a reviewer needs the trail to trust the result.

Columns (cells stay on one line):

| Column | Content |
|---|---|
| `ts` | ISO 8601 timestamp |
| `phase` | The phase or workstream |
| `decision` | What you chose or did, in one line |
| `why` | The reason, in plain words |
| `evidence` | A pointer, not prose: commit SHA, PR number, `file:line`, or an artifact path |
| `result` | The outcome: `tests green`, `reverted`, `INCONCLUSIVE`, `open` |

Example row:

```
2026-05-24T09:40:00Z	harness	took screenshots of the old version before any change	to compare old against new	scripts/snapshot.sh, baseline/	saved 120 reference screenshots
```

Rules:
- Log decision points and checkpoints, not every action: a fork, a finished unit with its check result, a revert with its trigger, a blocker.
- The log is append-only. To correct a wrong row, add a new row that replaces it. Never edit or delete a row.
- Before you hand back, check each row against what happened. Add rows for missing forks or reverts.
- Optional: spawn a fresh subagent to read the log and flag weak evidence, skipped checks, and risky choices.

## Phase E: Verify and hand back

Check the whole result against the Phase A definition of done, on the real product, not only the verification script. Encode any repeated correction as a check, a lint rule, or a script.

**Reply:** the workflow that you designed, the rigor level and why, the log path, what is verified against the definition of done, and what is still open.
