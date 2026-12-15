---
name: technical-writing
description: Writing standard for docs, READMEs, RFCs, design docs, and PR descriptions. Combines Diataxis structure, Google developer style, ASD-STE100 rules, Global English, and a list of AI writing patterns to remove. Use when you write or review technical documentation or a PR description.
---

# Technical writing

Adapted from pstack by Lauren Tan (MIT, see `LICENSE`). The STE rules in `AGENTS.md` still apply. This skill adds document structure and pattern checks.

Write so that a tired engineer understands on the first read.

- Cut every word that does no work.
- Use the short, everyday word: "use", not "utilize" or "leverage".
- Write the real symbol, file, flag, or command name, not a description of it.
- Do not invent jargon. Explain a named pattern the first time you use it.
- Be specific. Not "schema changes can cause issues", but "a column rename fails the build".

## Pick the mode first (Diataxis)

One document has one mode. To cover two modes, split the document and link the parts.

- **Tutorial (learning by doing).** Say what the learner builds. Each step gives a visible result. Say what the learner must see.
- **How-to guide (steps to a goal).** Solve the reader's problem. Assume competence. Give actions only. Name the guide after the task.
- **Reference (facts for lookup).** Describe only. Be dry and complete. Follow the structure of the thing that you describe.
- **Explanation (understanding and why).** Cover one topic. Give context: design decisions, history, constraints, alternatives. Opinion is allowed here only.

## Sentences (Google developer style)

- Talk to the reader as "you", in the present tense.
- Write instructions as commands. Put the condition before the instruction. Put the common case first.
- Do not use "please", "simply", "easy", or "quickly" in a procedure.
- Do not announce what comes next. Do not start two sentences in a row with the same phrase.
- Make link text say where the link goes.
- Headings carry the point, in sentence case. Use one h1 per page. Do not skip heading levels.
- Use numbered lists for sequences and bullets for everything else. Introduce a list with a full sentence. Keep items parallel.
- Put code in code font and UI elements in bold. Use serial commas. Do not write "etc.".

## No double readings (Global English)

- Keep "only" and "not" next to the word that they change.
- Break up long noun strings.
- Make every "it", "they", and "this" point to one clear thing. Do not use "this" or "which" for a whole clause.
- Keep small structure words such as "that".
- Use periods, not semicolons or em dashes. Do not use slashes or "(s)".
- Call each thing by one name everywhere.
- Do not use idioms, Latin abbreviations, or metaphors.

## Remove AI writing patterns

- No trailing "-ing" phrases that add no fact ("ensuring...", "highlighting...").
- No vague sources ("experts believe"). Name the source or delete the claim.
- No AI vocabulary: additionally, crucial, delve, enhance, foster, landscape, pivotal, showcase, testament, underscore, vibrant.
- Write "is" or "has", not "serves as", "stands as", "boasts", or "features".
- No "not just X, but Y". State the point.
- Do not force ideas into groups of three.
- No "from X to Y" unless X and Y are on a real scale.
- A colon goes before a list or an example, not in the middle of a sentence as a connector.
- Do not bold every name. Do not use a bold label that repeats its line.
- No decorative emojis. Use straight quotes.
- No chatbot phrases ("I hope this helps"). No praise or agreement openers.
- One hedge at most: "may".
- No generic conclusions. State specific plans or facts.
- No abstract nouns used as metaphors: substrate, vector, primitive, surface, scaffolding, paradigm, north star, flywheel. Use the concrete word.
- Say what the thing does, not how it feels. Give the mechanism or the number.
- Cut a sentence that could appear unchanged in another project's docs.

## PR descriptions

A PR body is a briefing that a reviewer reads in one minute. All rules above apply, except the Diataxis modes. Do not paste logs, SHA lists, or metric tables. Link to them. Commit messages follow the `commit` skill.

## Repository specifics

- Write real paths.
- Make every count or tree in a doc true at the commit that adds it. Include the command that regenerates it.
- Product UI strings are not documentation. Follow the product's copy guidelines for them.
