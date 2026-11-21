# Tablet: test protocol on the iPad

## Context

The only way to know what the iPad does is to test on it: iPad Pro 11-inch 2nd generation, iPadOS 27.0.1. Several facts in the spec come from older systems and are not confirmed on this one. This item is the written checklist and its results, used by the spikes that need the device. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Install: open the hosted app (`tablet-hosting`) in Safari, add it to the home screen, open it from the icon: full screen, no Safari bar, landscape.
- Offline: airplane mode, force close, open again: the app and its demo data are there.
- Survival: force close, reboot, a week without opening: the database is intact.
- Measure: cold start, warm start, memory and responsiveness of « Le mois » and « À classer » with the demo data.
- Use the fictional demo data only, until `tablet-data-protection` is done and the owner agrees to copy the real database.
- Record every result with the date and the iPadOS version under Progress, with what was not tested.

## Progress
