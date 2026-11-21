# Tablet: host the static app over HTTPS

## Context

A home-screen web app is installed from a web address, and service workers (offline use) need HTTPS. The static export holds no private data (the user guide screenshots are demo data), so it can sit on a free static host; the database never goes there. No Apple service may be involved (owner). The choice of host is open: GitHub Pages is the obvious one, but Pages on a private repository may need a paid plan (not verified), and the repository becomes public only when the owner decides. Changing CI or deployment needs the owner's explicit approval (project and global rules). Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Pick a host with the owner: a free static host over HTTPS, no account tied to Apple, usable while the repository is private. Write the choice and the reason here.
- A build of the tablet target (`tablet-transport-seam`) is published to it. Decide manual upload or a CI job; a CI job is a CI change to approve first.
- Check that the published files contain no personal data: no database, no `inputs/`, no `config/` of the data folder.
- Check the address opens on the iPad over HTTPS and serves the service worker.

## Progress
