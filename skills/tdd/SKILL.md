---
name: tdd
description: Fix a bug test-first. Write a focused regression test that fails before the fix and passes after it. Use when the user asks for TDD, a failing test, or a regression test, or when a bug has an obvious, cheap local test path. Skip when the test path is unclear, expensive, or integration-heavy.
---

# TDD bug fix

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`).

Make the broken behavior executable before you change production code. The goal is a focused regression test that fails before the fix and passes after it.

Do not force a test when it is not practical. Skip a new test when it needs a broad harness, brittle mocks, slow end-to-end infrastructure, production-only state, vague repro steps, or large unrelated fixture changes. Use the closest useful check instead.

## Workflow

1. **Understand the bug.** Name the intended behavior, the current behavior, the affected path, and the smallest observable repro.
2. **Choose the narrowest executable check.** Use the closest test type that the codebase already uses for that path. If no practical test path exists, do not build one from scratch.
3. **Write the failing test first.** Write the smallest test that catches the bug. Encode the intended behavior, not the current implementation.
4. **Run the test before the fix.** Confirm that it fails for the intended reason. If it passes, or fails for another reason, correct the test first.
5. **Fix the bug.** Make the smallest production change that gives the intended behavior. Keep nearby contracts.
6. **Run the test again.** Confirm that it passes. Run the nearby tests.

## If a failing test is not practical

Use the closest executable check: a targeted script, a repro command, browser automation (`playwright-cli` skill), a snapshot comparison, a log assertion, or a focused integration check.

No new test is better than a bad test. A bad test has one of these problems:

- It mostly tests mocks.
- It encodes implementation details.
- It depends on timing or global state.
- It needs expensive infrastructure for a small fix.
- It is deleted right after it proves the fix.

## Guardrails

- Do not change a test to match a wrong implementation.
- Do not weaken an existing assertion unless the expected behavior changed for a clear reason.
- Keep the test focused on the bug. Do not add broad fixture changes or unrelated coverage.
- If the bug is flaky, make the test deterministic where possible. Name the signal that the test locks down.
- If the bug shows a wider class of failures, land the focused test first. Then consider tests for the related cases.

## Reply

- Name the failing test (or check) and the failure that it produced before the fix.
- Name the passing run after the fix, and any nearby checks that you ran.
- If you could not show a failure before the fix, say why. Describe the closest check that you used.
