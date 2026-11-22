# The published history still carries a work identity

## Context

The repo was restarted from a single anonymised commit (the author is the GitHub noreply address). From the 91st commit on, the commits were authored and committed with the owner's real full name and a corporate work email: 124 of 231 commits at the time of the review (2026-11-18), 112 of them already on `origin/main`. The identity came from the user-level git config (`~/.gitconfig.local`). The repo is meant to become public (the owner's call), and this metadata would be published with it.

Owner decision (2026-11-18): the existing history is not rewritten.

## To do / to investigate

- Before switching the repo to public, the owner decides whether the visible history is acceptable as it is (a rewrite stays an explicit, separate decision, with a force-push).
- Delete this item once that decision is taken.

## Progress

- 2026-11-18: found by a code review; history rewrite refused by the owner.
- 2026-11-19: this checkout now has a repo-local `user.name` and `user.email` (the noreply identity of the first commit), so new commits and the `v0.2.0` tag no longer use the work identity. A fresh clone or another machine needs the same `git config --local`.
- 2026-11-22: re-checked: this checkout still has a repo-local `user.name` and `user.email` set to the noreply identity of the first commit. The item stays open until the owner decides about the visible history before the repository goes public.
