# spec:status

See where every spec stands, and the next command for each.

---

`spec:status` lists every spec: its state, how many tickets are done, blocked and pending, what it waits on (`After:`), its review result, its pull request, and the command to run next. The review result is the Gate column, read from the spec's `review/result.md`: `passed`, `failed`, `flagged`, `blocked <n>` when a fix round left gates failing, `unreadable` when the file has no whole `**Result:**` line holding one of those three words (fix that line by hand, or rerun `spec:review` to write the file again), or `-` before the first review. With no older review rollup, a `passed` result makes the spec Ready to complete. It reads each `spec/<name>` branch straight from git, so the answer doesn't depend on which branch you have checked out. In a GitHub project it also asks for each branch's pull request through `gh`; set `status.pullRequests` to `false` in `.claude/workflow-config.json` to skip that. If the lookup fails, the pull request column says `unknown` and everything else still shows.

A spec that exists only as a folder on your current branch, with no `spec/<name>` branch and nothing on the default branch, shows as `Unbranched (on <branch>)` with no branch or PR. Give it a branch with `spec:triage`, or merge it into the default branch. `spec:diff` and `common-ground` count it as outstanding.

Completed specs are hidden; `spec:status --all` shows them. The command changes nothing.

When the repository still holds a `marker.json` that the v0.5.4 ticket guard wrote under `.git/ticket-guard/`, the command prints a warning that nothing reads the file, with the `rm` command that deletes it. It leaves the file in place and exits as it would without it.
