# Refactoring

You own the contract. The structure changes. The behavior does not.

This is the only playbook where the subtraction principles apply by default. If the cleanup reveals a missing feature or a real bug, split it out. Ship the structural change first. For large or cross-cutting structural work, use the `figure-it-out` skill.

1. Pin the behavior first. Trace the subsystem to learn its contract. Write a characterization test, a snapshot, or an equivalence script before you move any structure. A type check or a lint run is not a pin.
2. Name the structure that the code is missing (principle "Model the domain"). Keep plain code when the shape is already clear and local. The reshape must delete branches or invalid states. It must not add indirection.
3. Name the target shape: the module layout, types, and call graph that you would build today. If the target crosses a function boundary, sketch two shapes and pick one.
4. Subtract before you add. Delete dead code, inline wrappers with one caller, remove duplicate validators and stale references. Then add the new shape. Revert any speculative cleanup that "might help".
5. Move in small steps. Keep the pin green after each step.
   - For an API reshape, migrate every caller and delete the old API in the same change. Do not add compatibility shims.
   - Check every rename against the actual files. Renames often miss uses in strings, docs, and config.
6. Prove that behavior did not change on the real artifact. For a larger reshape, run an equivalence check: a script that compares old and new outputs, or a recorded baseline replayed against the new code.
7. Confirm that the change earns its place. The measure is lower reader load. If the diff does not lower reader load somewhere, revert it.
8. Order the commits: the subtraction, then the reshape, then any follow-up cleanup. If the user asks for a PR, follow `opening-a-pr.md`.

**Reply:** the structure that changed, the pin, the equivalence proof, the change in reader load, and what shipped or was reverted. No new behavior.
