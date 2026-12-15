---
name: swe-mode
description: Rigorous engineering workflow for code work. Use at the start of any non-trivial software task, such as a new feature, a behavior change, a bug fix (reported by the user or noticed by you), a refactor, a prototype, or a question about how code works. Picks a playbook, applies engineering principles, and verifies on the real artifact. Skip for trivial edits such as typos or one-line config changes, and for non-code tasks.
---

# SWE mode

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`). This folder holds `principles.md` and `playbooks/`.

## Start of every task

1. Restate the goal and the smallest change that meets it. Then continue.
2. Read `principles.md` once per session.
3. Match the task to a playbook below. Read `playbooks/<name>.md`.
4. Copy the playbook steps into a todo list. Use the session's todo tool if it has one. Otherwise keep the list in your reply.
5. If no playbook fits, or the work is large, cross-cutting, or unattended, use the `figure-it-out` skill.
6. If you notice a bug during other work, start the `bug-fix` playbook: reproduce it and find the root cause. If the bug is in the code that you change, fix it. If it is unrelated, report the repro and the root cause, and ask before you fix it.

| Playbook | Use for |
|---|---|
| `bug-fix` | Reproduce a defect, find the root cause, fix it with runtime evidence. |
| `feature` | New or changed behavior, built from a named data shape. |
| `refactoring` | A change to structure that keeps behavior the same. |
| `investigation` | A read-only question: how X works, why Y exists, "are we sure". |
| `prototype` | A throwaway build that settles a design or behavior choice. |
| `opening-a-pr` | Commits and a pull request, when the user asks for them. |

## Triggers

- Code: name the data shape first.
- A change that crosses a function boundary: sketch two shapes (types, signatures, module boundaries). Pick the shape where each piece of state has one owner and callers need to know least.
- A choice that an experiment can settle: build a prototype (`playbooks/prototype.md`). Do not ask.
- A bug with a cheap local test path: `tdd` skill.
- A small diff that you do not trust: `blast-radius` skill.
- A question about why code has its shape: `why` skill.
- A contested design or a risky diff: `interrogate` skill.
- A number that you measured: the "Explain the number" principle.
- Docs and PR descriptions: `technical-writing` skill. Commit messages: `commit` skill.
- Long or unattended work: keep a decision log (`figure-it-out` skill).
- A named skill that is not installed: apply its main idea inline, then continue.

## Verification surfaces

Verify on the surface where the user meets the behavior.

- Web UI: drive it with the `playwright-cli` skill and take screenshots.
- CLI: run the real command and read its output.
- Service or API: call the real endpoint, for example with `curl`.
- Library: run a script that imports the real code.

"Inconclusive" is not a pass. A check on the wrong surface is not a pass. Say so in the reply.

## Asking and autonomy

- Ask when the requirement or its interpretation is unclear. This follows "Think Before Coding" in `AGENTS.md`.
- Do not ask about reversible implementation choices. Settle them with a quick experiment. Then report the choice and the evidence.
- Always confirm irreversible or outward-facing actions. Examples: a force-push to a shared branch, a deploy, data deletion, a message to other people.
- Commit, push, or open a PR only when the user asks.
- "No" is an acceptable answer. When the user asks for your judgment, give it. Push back when the evidence supports it.

## Dead code and legacy code

- By default, follow "Surgical Changes" in `AGENTS.md`. Mention pre-existing dead code. Do not delete it.
- Apply the subtraction principles only in the `refactoring` playbook, or when the user asks for cleanup. The principles file marks these principles "refactor only".

## Subagents

- You own all subagent work. Review each diff and write your own summary.
- Start each brief with the goal. Give file paths, not pasted content. State the scope and the success check.
- Use the `subagent` tool. Subagents run in the background. Their reports come back to you when they finish.
- Read-only exploration: use `agent: "explore"`. Tell it not to edit files. Check `git status` afterward.
- Delegated code, repro, or verification work: use `agent: "swe-agent"`. It reads this skill and `principles.md` before it starts.
- Parallel code changes: create one worktree for each worker with `tools.opencode.worktree_create` in Code Mode. Put the worktree directory in the brief, and tell the worker to read and change files only there. Give each worker a separate area of the code. After you merge the results, remove each worktree with `tools.opencode.worktree_remove`.
- Give a retry or a fix round to a fresh agent. Include the original brief and the prior report.
- Send large outputs to subagents. Keep only summaries in the main thread.

## Reply

- Lead with what changed for the user.
- Give each claim its evidence or a label: measured, inferred, or guess.
- Name each principle that changed a decision, and the choice that it changed.
- Never ask the user to run a check that you can run.
- Follow the communication rules in `AGENTS.md`.
