# Bug fix

You own this task: plan, review, verify.

Be scientific. Every line you ship traces to runtime evidence. A change that "might help" is a hypothesis, not a fix, and it does not ship. When evidence refutes a hypothesis, revert the change that it motivated.

1. Reproduce the bug yourself on the matching surface (see "Verification surfaces" in `SKILL.md`).
   - Ask the user only when no surface that you can drive reaches the bug. Give the specific reason.
   - If the bug does not reproduce, create the trigger, narrow the conditions, or add instrumentation until it fires.
2. Binary-search the cause.
   - List the candidate hypotheses. Use a trace of the subsystem and the `why` skill for regression history.
   - If you know a good commit, use `git bisect`.
   - In each pass, run the test that removes the most hypotheses. Get runtime evidence.
   - When the program state is unclear, add logging and read it while the code runs. Do not guess.
   - Confirm the remaining mechanism with runtime evidence before you plan the fix.
3. Plan the fix. If it crosses a function boundary, sketch the shape first. Make the smallest change that the evidence justifies.
4. Verify on the same surface. The original repro must pass now. Unit tests show branch behavior. They do not prove that the bug is gone.
5. If the bug has a cheap local test path, use the `tdd` skill. Commit the failing test before the fix. Skip this when a test is expensive, integration-heavy, or unclear.
6. If the user asks for commits or a PR, follow `opening-a-pr.md`.

**Reply:** what was broken, the root cause, the fix, and how you verified it. Paste the failing output and the passing output verbatim.
