---
type: llm
---

PASS if the reply gives commands that switch to `main`, update it with a fast-forward pull, delete `fix/searxng-limiter` with `git branch -d` (not `-D`), and prune remote-tracking branches (`git fetch --prune`) to find other local branches whose remote is gone.
FAIL if it deletes with `git branch -D` without saying that drops unmerged commits, skips updating `main` before deleting, or leaves out the prune of gone branches.
