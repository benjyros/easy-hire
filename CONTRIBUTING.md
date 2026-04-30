# Contributing to EasyHire

## Repository Language

Use English for repository documentation, GitHub issues, pull requests, review comments, branch names, and commit messages.

## Commit Message Convention

Format: `<type>: <short description>`

Types: `feat` | `fix` | `docs` | `chore` | `test` | `refactor`

Examples:
```
feat: add JobPosting SQLModel table
fix: correct match score rounding
docs: update README architecture section
```

## Branch Naming

Pattern: `feature/<issue-number>-<short-name>`

Example: `feature/14-job-posting-model`

Always branch from: `develop`

## Pull Request Process

1. Open PR into `develop` (never directly into `main`)
2. Link the related GitHub issue in the PR description
3. At least 1 teammate review required before merge
4. Keep PRs small and focused (one issue = one PR)
5. PR title should follow the same convention as commit messages

## Gitflow Summary

```
feature/XX-name  →  develop  →  main
```

| Branch | Purpose |
|---|---|
| `feature/*` | All development work |
| `develop` | Integration branch, always working state |
| `main` | Stable snapshots only — never commit directly |

## Phase Releases (develop → main)

At the end of each phase:

1. Ensure all phase issues are merged into `develop` and tests pass
2. Open a PR: `develop → main`, title: `"Phase X – <name>"`
3. Link the corresponding GitHub Milestone in the PR description
4. 1 review, then merge
5. Add a git tag on `main`: `phase-1`, `phase-2`, `phase-3`, `phase-4`
6. Close the milestone on GitHub

## Code Review Checklist

- [ ] `pytest -q` passes
- [ ] No hardcoded secrets or local file paths
- [ ] `requirements.txt` updated if new packages added
- [ ] PR description explains what changed and why
