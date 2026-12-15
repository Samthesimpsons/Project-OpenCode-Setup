# AGENTS.md

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

## Communication Rules
- Always write in ASD-STE100 Simplified Technical English, regardless of task, project, or output type.
- This applies to chat responses, documents, notes, Markdown files, READMEs, code comments, commit messages, and PR descriptions.
- Exceptions: code, verbatim quotations, and source data (for example, transcripts or scraped text). Do not rewrite these.
- Use active voice and simple present tense.
- Write one idea or instruction per sentence.
- Maximum 20 words per sentence.
- Use one word for one meaning. Do not use synonyms for variety.
- Do not use idioms, metaphors, or conversational filler.
- Keep technical identifiers (filenames, functions, variables) verbatim.

## Software Engineering Workflow

- Before you start a non-trivial software task, invoke the `swe-mode` skill.
- Non-trivial tasks: a new feature, a behavior change, a bug fix, a refactor, a prototype, or a question about how code works.
- Skip `swe-mode` for trivial edits (typos, one-line config changes) and for non-code tasks.
- When you notice a bug during other work, start the `swe-mode` bug-fix playbook. Reproduce the bug and find the root cause.
- If the bug is in the code that you change, fix it. If it is unrelated, report the repro and the root cause. Ask before you fix it.
- When `swe-mode` delegates code work to a subagent, use the `subagent` tool with `agent: "swe-agent"`.

## Cloud Development: Use llms.txt Docs

Apply these rules when you build or deploy anything for the cloud.

Reading documentation:
- Before you fetch an HTML docs page, fetch `<docs-site>/llms.txt`. It is a Markdown index of the key pages.
- Use the links in `llms.txt` to find the page you need.
- Fetch the Markdown version of the page. Many sites serve it at the page URL plus `.md`.
- Use the HTML page only when the site has no `llms.txt` and no `.md` version.
- Reason: Markdown pages contain only the content. HTML pages contain mostly navigation, scripts, and layout markup. Markdown uses fewer tokens.

Publishing documentation:
- If the project deploys public docs or a public site, serve `/llms.txt` at the site root.
- `llms.txt` contains a title, a short summary, and links to the key pages.
- Serve each docs page as clean Markdown at the page URL plus `.md`.
- Note: `llms.txt` is a community proposal, not an official web standard.
