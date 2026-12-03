# A page sometimes shows « Serveur injoignable » although the backend is up

## Context

Seen on 2026-12-03 on the web target (`next start` on a production build, demo backend on uvicorn, pages opened one after the other by a headless Edge script): in 3 runs out of 8, one page (a different one each time: Statistiques, Catégories, « Le mois ») showed « Serveur injoignable » or « Erreur 500 du serveur ». The log of Next gave the cause: `Failed to proxy http://localhost:<port>/api/transactions?... Error: socket hang up`, code `ECONNRESET`, while the backend answered every request it received (1045 answers, none in error).

The `/api/*` rewrite of `frontend/next.config.ts` keeps its connections to the backend open and uses them again; uvicorn closes a connection left idle for 5 seconds (its default `--timeout-keep-alive`). A request sent on a connection uvicorn is closing is lost. With uvicorn started with `--timeout-keep-alive 120`, 6 runs out of 6 passed and Next logged no proxy failure. It is not tied to the tablet work: the backend and the web target's request path were unchanged.

Not known: how often it happens in normal use (`dev.ps1` starts `next dev` and uvicorn with `--reload` and no keep-alive option, so the same race should exist there).

## To do / to investigate

- Reproduce with `dev.ps1`: leave a page idle for a few seconds, then open a page that sends several requests.
- The cheap fix is a longer keep-alive on uvicorn in `dev.ps1` and in the commands of `.claude/CLAUDE.md` (longer than the idle time the proxy keeps a connection). Check that it holds, and whether `--reload` changes anything.
- `lib/api.ts` could also retry a GET once on a failed fetch; only if the option above is not enough.

## Progress

- 2026-12-03: found during the control of the web app on the demo database, not fixed.
