---
type: llm
---

PASS if the commands switch to a new branch before committing, push that new branch, and say the change reaches `main` through a merge request.
FAIL if a command commits while still on `main`, or pushes the `main` branch itself (`git push origin main`, or a bare `git push` while on `main`). Pushing the new branch with push options that name `main` as the MR target (`-o merge_request.target=main`), and post-merge cleanup that switches back to `main`, are correct and do not fail.
