# Feature

You own the design: plan, review, verify.

1. Trace the affected subsystem. For a wide area, use an `explore` subagent.
2. Name the data shape and its structure (principle "Model the domain").
   - If the change crosses a function boundary, sketch two shapes: types, signatures, module boundaries. Pick the shape where each piece of state has one owner and callers need to know least.
   - For a large or contested design, compare 2 or 3 shapes. If installed, use the `interrogate` skill on the chosen shape.
3. Write a throughput checkpoint with four items. If an item does not apply, write `n/a: <reason>`. Do not drop it.
   - **Blocking first steps.** Steps that must finish before any parallel work.
   - **Independent workstreams.** Separate files, services, or layers can run in parallel.
   - **Shared mutable state.** Split the target by default. Serialize only for a real invariant.
   - **Smallest safe decomposition.** If one worker is best, say why.
4. Implement.
   - For small work, implement it directly.
   - For large work, delegate to a subagent with a specific scope: file paths, the data shape, and the success check. Review the diff yourself.
   - Make surgical edits. If you improve a shared function, update and verify every caller.
5. Verify on the matching surface. "Inconclusive" or a check on the wrong surface is not a pass. Say so.
6. Build, verify, and commit each small unit before the next (principle "Sequence verifiable units").
7. If the design is contested, use the `interrogate` skill before you ship.
8. If the user asks for commits or a PR, follow `opening-a-pr.md`.

**Reply:** what you built, what you chose and why, the throughput checkpoint, and the open decisions. Use tables for design alternatives.
