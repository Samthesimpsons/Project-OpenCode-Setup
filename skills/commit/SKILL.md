---
name: commit
description: Write git commit messages as one Conventional Commits line, with no body and no attribution. Use whenever you create, amend, or reword a git commit in any repository.
---

# Commit

Write every commit message as one line in the Conventional Commits format.

## Format

```
<type>(<optional scope>)<optional !>: <subject>
```

- Type: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, or `revert`.
- Scope: optional. Use a short noun for the area, for example `api` or `notes`.
- `!`: add it before the colon for a breaking change.
- Subject: use the imperative mood. Start with a lowercase word. Do not end with a period.
- Length: 72 characters at most for the full line.
- Style: write the subject in ASD-STE100 style. Use simple words and active voice.

## Rules

- Do not write a body or a description paragraph.
- Do not add trailers. This includes `Co-Authored-By`, "Generated with", and session links.
- Use one `-m` flag only: `git commit -m "<line>"`. Do not use a HEREDOC.
- Before you commit, read `git diff --staged`. Make the subject name the real change.
- Pick the type from the main purpose of the change. If the change has two purposes, make two commits.
- If the repository has its own commit rules (for example, a commitlint config or `CONTRIBUTING.md`), use its types and scopes. Keep the one-line and no-attribution rules.

## Examples

```
feat(auth): add token refresh endpoint
fix(parser): handle empty input file
docs: add equity analysis notes and source transcripts
refactor(store)!: replace sync store with async store
```
