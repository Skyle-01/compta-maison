# Release profile

Read by the `changelog` and `release` skills. Facts only; the rules live in the skills.

Project release doc: none

## Changelog

- File: CHANGELOG.md (created 2026-11-18, 0.1.0 written after the fact from the project's state)
- Format: Keep a Changelog 1.1.0, French section names (Ajouté, Modifié, Obsolète, Supprimé, Corrigé, Sécurité), `## [Non publié]` on top, then `## [x.y.z] - YYYY-MM-DD`
- Language: FR (the app and the user guide are French; decided: 2026-11-18)
- Audience: client, meaning the people using the app: no code, file or command names, one sentence on what changes for them (no existing entries to infer from; decided: 2026-11-18)
- Entry limit: 2 sentences, about 300 characters
- Commit rule: same commit as the code (the 0.1.0 and 0.2.0 entries were written together in one commit, as they cover the history so far)
- Docs entries: published docs only; `docs/guide.md` is the user guide shown by the Aide page, and a guide edit rides on the feature's own line, with no separate "Docs" line
- Extra: none

## Version

- Source of truth: frontend/package.json (`"version"`)
- Other places, each with how to update it:
  - frontend/package-lock.json: regenerate with `npm version <x.y.z> --no-git-tag-version --prefix frontend` (it sets both `version` fields, the file's own and the root package's)
  - backend: none (no version in `pyproject.toml`)
- Scheme: SemVer
- Bump rule (used by `release`): from the changelog sections, `Ajouté` or `Modifié` gives a minor, only `Corrigé` a patch; no major while the version is 0.x (proposed 2026-11-18)

## Branches

- Topic branches: none (commit directly to `main`; no pull requests, `.claude/CLAUDE.md` Git convention)
- Release commit branch: main
- Merge topic into the release commit branch: n.a.
- Topic merge title: n.a.
- Release target: same as the release commit branch
- Merge into the target: none
- Merge commit title: n.a.
- Release commit branch after release: unchanged
- Push: `main` and the tag to `origin`, each only on the owner's explicit approval

## Tag

- Format: vX.Y.Z, annotated (decided: 2026-11-19, v0.2.0 is the first tag; 0.1.0 was never tagged)
- Message: "compta-maison X.Y.Z"
- Placed on: the release commit

## Build and delivery

- Release commit: `chore: release vX.Y.Z`
- Build: none (a local app, no artefact; CI `.github/workflows/ci.yml` runs on every push)
- Artefacts: none
- Manual steps: none
- Checks not runnable locally: none

## Delivery mail

- Recipients: none (personal local app, nothing is delivered)
- Channel: none
- Register: n.a.
- Install section: no
- Install / upgrade instructions: none

## Pitfalls

- The project had no changelog and no tag until 2026-11-18; `frontend/package.json` still carried `0.1.0` from the project's creation, which became the first entry. The dates of the two entries are the first commit (0.1.0) and the day they were written (0.2.0).
- A release is not tagged or pushed by the changelog work: tagging and pushing are the owner's separate decisions.
