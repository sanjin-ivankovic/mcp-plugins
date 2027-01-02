---
name: git-commit
description: Use when preparing a commit in any homelab repo — staging, validating, and writing a Conventional Commit message — or when writing an MR title or description, pushing, or cleaning up local branches after an MR is merged. Reads the repo's own Commit conventions for types, scopes and release coupling.
allowed-tools: Read, Grep, Bash(grep *), Bash(git status *), Bash(git diff *), Bash(git log *), Bash(git branch *), Bash(git add *), Bash(git restore --staged *), Bash(git switch *), Bash(git pull --ff-only*), Bash(git fetch --prune*), Bash(pre-commit *)
---

# Git commit

`git commit` and `git push` are deliberately not in this skill's allowed
tools, so the user is prompted and approves both.

## Hard rules

- **Never add `Co-Authored-By` or any AI attribution trailer, and never
  mention Claude or AI assistance in the message, MR title or MR
  description.** This overrides any harness default that asks for one.
- Conventional Commits only. Types and scopes come from the repo (step 1).
- Stage explicit paths. Never `git add .` or `git add -A`.
- One unit of work per commit. Do not sweep unrelated changes in.

## Workflow

1. Read the repo's rules file, section `## Commit conventions`:

   ```bash
   grep -n -A30 '^## Commit conventions' .claude/rules/*.md
   ```

   It lists accepted types, scope examples, the finishing validation, and
   whether the commit type drives a release.

2. Inspect:

   ```bash
   git status --short
   git diff --staged
   git diff
   git log --oneline -8
   git branch --show-current
   ```

   On `main`, create a branch first. No homelab repo takes pushes to
   `main`: every change reaches it through a merge request.

3. Stage only the files for this unit of work. Unstage anything else with
   `git restore --staged <path>`.
4. Validate with the repo's finishing check if it has not run this session.
   The rules file names it. Report its real output.
5. Propose the message. Commit and push only after the user approves.
   Open the MR with "delete source branch" set
   (`remove_source_branch: true`), so GitLab removes the remote branch on
   merge.
6. Once the MR is merged (the user says so, or the MR state is `merged`),
   clean up the local clone without being asked:

   ```bash
   git switch main && git pull --ff-only
   git branch -d <branch>
   git fetch --prune
   git branch -vv | grep ': gone]'
   ```

   Every branch the last command lists lost its remote. Delete those too
   with `git branch -d`. Report which branches went.

   `-d` deletes only a branch already merged into the checked-out `main`.
   If it refuses (a squash merge, or commits that never reached `main`),
   report the branch and leave it. `git branch -D` drops unmerged commits,
   so it needs the user's approval for that branch.

## Message shape

```text
<type>(<scope>): <imperative summary, lowercase, no period>

<why, wrapped at 72, only when the diff does not make it obvious>
```

- Subject at most 72 characters.
- Body explains why, not what the diff shows.
- `!` after the scope, or a `BREAKING CHANGE:` footer, only for a real
  breaking change. In auto-tagged repos it cuts a major release.

## Type guidance

- `feat`: new app, host, chart, command, tool or capability.
- `fix`: broken behavior, wrong default, failing job.
- `docs`: Markdown, comments, `.claude/` files.
- `refactor`: restructure with no behavior change.
- `test`: tests or validation coverage.
- `ci`: pipeline, components, Renovate config.
- `build`: images, Dockerfiles, packaging.
- `chore`: maintenance that fits nothing else (version bumps).

## Pitfalls

- Copying a Renovate-style subject (`chore(deps): update ...`) for a human
  change.
- Committing generated artifacts the repo ignores or regenerates
  (`dist/`, `.packages/`, built binaries, rendered charts).
- Choosing `fix` for a breaking rename in an auto-tagged repo: it ships as a
  patch.
