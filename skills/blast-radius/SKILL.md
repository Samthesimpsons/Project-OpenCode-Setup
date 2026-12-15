---
name: blast-radius
description: Find what a change can break outside its diff before it ships, and prove the one fact that makes it safe by running real code. Use for "blast radius of X", "what could this break", or when you review a small diff that you do not trust.
---

# Blast radius

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

Find what a change breaks somewhere else, before it ships. A list of callers is not the job: `grep` finds those in a second. The job is the breakage that `grep` does not show.

## Do not trust your own write-up

A write-up that sounds right has no value on its own. It sounds convincing whether it is true or not. Find the one or two facts that the change's safety depends on, and prove them by running code.

### Levels of proof

For each fact that the safety depends on, reach the highest level that is cheap. Say which level you reached.

1. You said so. This has no value on its own.
2. You pointed at the line: a real `file:line`, or the library's own source.
3. You showed that the bad case cannot happen. You walked the failure step by step, and it does not get there.
4. You ran it. A script or test calls the real code and fails loudly if you are wrong.
5. You reproduced it in the running app.

Level 4 is usually one small script. It imports the same library version that the app uses and calls the exact function that worries you.

## Steps

1. **Read the change.** Read the diff and the symbols that it adds, changes, and deletes. Name what it now does differently, including what the diff does not spell out. Read the commits.
2. **Find the one fact that makes it safe.** Most changes that look risky are safe because of one fact. Example: "this call only drops cache entries that are already dead". If that fact holds, most risky cases are cleared. Spend your time here, not on a long list of maybes.
3. **Look where `grep` stops.**
   - Read the source of the library that the code calls. Check the pinned version and any local patch.
   - Work out when code runs: async ordering, teardown, retries, process exit.
   - Follow what a symbol search misses. Check API JSON, database columns, wire formats, and feature flags.
   - Check other languages that read the same bytes, and code three calls downstream.
4. **Rate each risk honestly.** Give each risk a real probability and a real cost. Keep the risks that you confirmed. List the risks that you checked and cleared separately. Cite a real `file:line`. A search that finds nothing is still an answer. Never invent a caller or an API.
5. **Prove the one fact.** Write a script or test that runs the real code. Run it. Paste the output.
6. **For a large or wide change,** ask 2 or 3 subagents the same question independently. Merge their answers. Different runs catch different real bugs.

## Reply

- **What it does.** What changed, including the part that is not obvious.
- **The one fact that makes it safe.** State it. Give the proof level that you reached and the proof. If you could not prove it, write "unproven".
- **Risks.** For each risk: how it breaks, the `file:line`, how likely and how bad, and how to check it. Paste the proof for the risks that matter.
- **Cleared.** What you checked, and why it is fine.
- **Before you merge.** The cheapest test or repro that catches the real bug, including the script that you wrote.
