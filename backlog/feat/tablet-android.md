# Tablet: the same app on Android

## Context

The owner has no Android tablet and Android is not a target for now (2026-11-21); an emulator is acceptable only if it costs little. The app is a progressive web app, which Chrome on Android installs from the same hosted files, so the iOS work should carry over unchanged. An APK is optional and not needed to install on Android. Android Studio and its emulator run on Windows. Later item. Depends on `tablet-installable-app` and `tablet-backend-in-browser`. Umbrella: `backlog/feat/tablet-port.md`.

## To do / to investigate

- Run the installed app in an Android emulator (Chrome): install, offline, database kept after closing the app.
- Check the facts that differ from iOS: storage persistence in Chrome, in-browser backend speed and memory (an emulator says little about a real tablet: say so in the result).
- Decide whether an APK is ever worth it (the web app may be enough).

## Progress
