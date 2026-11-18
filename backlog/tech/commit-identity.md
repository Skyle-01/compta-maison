# New commits still carry a work identity

## Context

The repo was restarted from a single anonymised commit (the author is the GitHub noreply address). From the 91st commit on, the commits are authored and committed with the owner's real full name and a corporate work email: 124 of 231 commits, up to the latest one, 112 of them already on `origin/main`. The identity comes from the user-level git config (`~/.gitconfig.local`), the repo-local `user.name` and `user.email` are empty. The repo is meant to become public (the owner's call), and this metadata would be published with it.

Owner decision (2026-11-18): the existing history is not rewritten.

## To do / to investigate

- Set a repo-local `user.name` and `user.email` (`git config --local`) to the noreply identity of the first commit (`git log --reverse --format='%an <%ae>' | head -1`), so new commits stop using the work one. Needs the owner's go: it changes the authorship of every future commit in this checkout.
- Before switching the repo to public, the owner decides whether the visible history is acceptable as it is (the rewrite stays an explicit, separate decision).

## Progress

- 2026-11-18: found by a code review; history rewrite refused by the owner, the local identity is still to be set.
