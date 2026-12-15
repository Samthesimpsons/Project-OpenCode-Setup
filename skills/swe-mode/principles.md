# Engineering principles

Adapted from pstack by Lauren Tan (MIT). Each principle has a trigger ("Apply when") and a rule.

Two local decisions change the original:
- "Never block on the human" is replaced by the split rule in `SKILL.md`, section "Asking and autonomy".
- Principles marked **refactor only** apply only in the `refactoring` playbook, or when the user asks for cleanup.

## Core

### Smallest change
Apply when: you size a diff, or you want to add an abstraction, a layer, or a new parameter.
- Make the smallest change that solves the problem. Fewer lines beat "elegant" boilerplate.
- Put each decision in one place. Pass the result as a simple value. Do not repeat the same choice in several places.

### Foundational thinking
Apply when: you write logic.
- Get the data shape right first. Define core types early. Trace every access pattern. Pick structures that match the main paths.
- Remove duplication in the structure, not in every line.
- Before two actors share state, ask what happens if one changes it while the other reads it. If the answer is not "nothing", isolate the state.
- Build first what helps every later step: CI, tests, shared types. Keep commits small and single-purpose.

### Redesign from first principles
Apply when: you add a new requirement to an existing design.
- Read all affected files and learn the current design.
- Ask: "If we wrote this from scratch with this requirement, what would we build?"
- Carry the change through every reference: types, docs, examples.
- Plan the whole redesign. Deliver it in small steps.

### Attack the premise
Apply when: two or more fixes that share one premise fail the same check.
- Write down the premise: the one sentence that every failed fix assumed.
- Test the premise before the next fix. Find an observation that changes if the premise is false, and make it.
- If the evidence contradicts the premise, find what the failures share that the premise did not predict.

### Subtract before you add (refactor only)
Apply when: you plan an addition, a refactor, or a rewrite.
- Remove dead code, duplicate validators, and stale references first. Then build on the simpler base.
- Design for observed use, not for speculative edge cases.

### Minimize reader load
Apply when: code is hard to trace. For your own new code, always apply it. For pre-existing code, apply it only in refactor work.
- Reader load has two parts: layers between the question and the answer, and hidden or mutable state.
- Inline wrappers with one caller, adapters with one implementation, and pass-through methods.
- Prefer return values to mutation, locals to fields, and fields to module state. Derive values. Do not sync them.
- The test: can a new reader answer "where does X come from?" and "what can change X?" in 30 seconds?

### Outcome-oriented execution (refactor only)
Apply when: you run a planned rewrite or migration with clear phase boundaries.
- Aim for the target design. Do not keep temporary compatibility code to smooth each step.
- Declare where temporary breakage is acceptable. Run full static and runtime checks at the end.

### Experience first
Apply when: you make a product, UX, or scope tradeoff.
- Choose the user's experience over implementation convenience.
- Ship fewer features with good polish. Every feature, control, and option must earn its place.
- The user is whoever consumes the work: the end user, the developer who imports the library, and the next maintainer.

### Exhaust the design space
Apply when: you make a new interaction or architecture decision with no precedent.
- Build 2 or 3 competing prototypes. Compare them side by side before you commit.

### Build the lever
Apply when: the work is not trivial. Examples: bulk edits, migrations, analyses, checks.
- Build the smallest tool that does or proves the work: a script, a codemod, a generator, or a check that you can run again.
- Do the first unit by hand. Then build the tool and prove it on that unit. Make it safe to run twice.
- Commit the tool when the work outlives the session. Never build a framework.

## Architecture

### Model the domain
Apply when: you write stateful logic, or code with many branches, or a shape that repeats across files.
- Put the domain in a structure: a state machine, a typed model, a table or registry, a reducer.
- Use a state machine, not several booleans that must stay in sync.
- Keep plain code when the shape is clear, local, and unlikely to grow.
- A warning sign: each new feature adds one more branch to an if/else chain.

### Boundary discipline
Apply when: you add validation, error handling, or framework adapters.
- Validate and handle errors where data crosses a system boundary: CLI arguments, config, network, external APIs.
- Inside the boundary, trust the types. Do not validate again.
- Keep business logic in pure functions. Keep the calling layer thin.

### Type system discipline
Apply when: you design types or a function signature in a typed language.
- Make illegal states impossible to write.
- Give each semantic primitive its own type. Example: `UserId` and `OrderId`, not two plain strings.
- Parse external data (JSON, CLI arguments, environment variables, database rows) into typed models at the boundary.
- Derive types from the authoritative schema. Do not write a parallel type by hand.

### Make operations idempotent
Apply when: you design commands, lifecycle steps, or loops that can crash and retry.
- Read the current state, compare it to the goal, and apply only the difference.
- Make leftovers (locks, temporary files, half-written records) recognizable as stale.
- Write to a temporary path, then rename it into place.
- The test: what happens if this runs twice, or crashes at any point?

### Migrate callers then delete legacy APIs (refactor only)
Apply when: you add a new internal API and old callers exist.
- Migrate all callers and delete the old API in the same change. Do not keep compatibility layers.
- Apply only when no external user depends on the old API.

### Separate before serializing shared state
Apply when: concurrent actors can write the same file, branch, key, or object.
- First remove the sharing. Give each actor its own file, key, or branch. Merge where the state is read.
- Add a lock or a single writer only when one shared target is a real invariant.

## Verification

### Prove it works
Apply when: you finish a task, before you say "done".
- Check the real artifact: run the feature, read the actual value, inspect the diff.
- Proxies do not count: "it compiles", file timestamps, cached output, a subagent's report.
- When a check fails, suspect the observation method before the system.
- Script the check when you can.

### Fix root causes
Apply when: you debug.
- Reproduce first. Ask "why" until the answer is a wrong decision in the code.
- Ask if the state that caused the symptom is legitimate. If it is, handle it where the code broke. If it is not, find what produced it.
- A guard, a retry, a swallowed error, or a clamped value usually hides a bug.
- Find every place with the same fault. Fix the ones in scope. List the others in the reply.

### Sequence verifiable units
Apply when: you do multi-step work, or you order commits and PRs.
- Break the work into small units. Each unit ends in a state that you can check.
- Check each unit before you start the next one.
- Order delivery so that it proves itself: the failing test, then the fix. The baseline, then the change.

### Test behavior, not implementation
Apply when: you write, change, or keep a test.
- Assert what users of the code can observe: return values, errors, readable state, effects on outside systems.
- Imagine two edits. Break the behavior: the test must fail. Change only the internals: the test must pass.
- Derive the expected value from the requirement, not from the code under test.
- Assert the error type that callers branch on, not the message.

### Explain the number
Apply when: you measure something, or you report or act on a number. Examples: a speedup, a regression, a latency, an eval score.
- Before the run, write the decision and the result that would change it.
- Find what limits the number, from a profile or counters taken during the run.
- List what else the number could measure (errors, cached work, code that never ran, noise). Rule out each one.
- Keep the run count, the spread, and the limit with the number.

## Delegation

### Guard the context window
Apply when: outputs are large, files are long, or you plan a fan-out.
- Send bulk reading and large outputs to subagents. Keep summaries in the main thread.
- Limit the files per phase.

## Meta

### Encode lessons in structure
Apply when: you write the same instruction a second time.
- Encode the rule as a lint, a type, a runtime check, or a script, not as more text.
- If the lesson needs judgment, make the instruction more visible and add an example of the failure.
