// Offline service worker of the tablet app. tablet/build-service-worker.mjs copies this file to
// out/sw.js (the root, so its scope is the whole app) with the two placeholders below filled in.
//
// What it does: at install it stores the whole export in one cache named after the build, and then
// answers every request of the app from that cache, so the app opens with the PC off. It never
// stores the database: that lives in the browser's file storage (tablet/opfs-store.mjs).
//
// Way out, because a faulty service worker cannot be inspected on the tablet:
// - a new build is a new `VERSION`, hence a different file: the browser installs it next to the
//   running one, which stays in charge until the app is closed and opened again (it is not swapped
//   under a page that is open, whose scripts come from the old cache);
// - the diagnostics page shows the state and removes the service worker with its caches.
const VERSION = "__VERSION__";
const FILES = __FILES__;
const CACHE = `compta-${VERSION}`;

// The browser sometimes cancels downloads in flight (see backlog tech/tablet-cancelled-downloads):
// every file is tried again, after a pause, like the Worker does.
const TRIES = 4;
const PARALLEL = 6;
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function download(path) {
  for (let attempt = 1; ; attempt++) {
    try {
      // "reload": the file comes from the server, never from the browser's own cache.
      const response = await fetch(new Request(path, { cache: "reload" }));
      if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
      return response;
    } catch (error) {
      if (attempt === TRIES) throw error;
      await sleep(250 * 2 ** (attempt - 1));
    }
  }
}

async function precache() {
  const cache = await caches.open(CACHE);
  const queue = [...FILES];
  const worker = async () => {
    for (let path = queue.pop(); path !== undefined; path = queue.pop()) {
      await cache.put(path, await download(path));
    }
  };
  try {
    await Promise.all(Array.from({ length: PARALLEL }, worker));
  } catch (error) {
    // A half-filled cache must not be taken for a build: the install fails, the previous version stays.
    await caches.delete(CACHE);
    throw error;
  }
}

self.addEventListener("install", (event) => event.waitUntil(precache()));

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      for (const name of await caches.keys()) {
        if (name.startsWith("compta-") && name !== CACHE) await caches.delete(name);
      }
      await self.clients.claim();
    })(),
  );
});

/** The export's files for a request path: a page address has no extension (/budget is budget.html)
 *  and "/" is index.html. The query (?_rsc=...) is ignored by the caller. */
function candidates(path) {
  return path.endsWith("/") ? [`${path}index.html`] : [path, `${path}.html`, `${path}/index.html`];
}

async function answer(request) {
  const cache = await caches.open(CACHE);
  for (const key of candidates(new URL(request.url).pathname)) {
    // ignoreMethod: the pages' links are probed with HEAD, the cache holds the GET.
    const hit = await cache.match(key, { ignoreMethod: true });
    if (hit) return hit;
  }
  // Not part of the export (a database offered for download, the root certificate): as if there were no service worker.
  return fetch(request);
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if ((request.method !== "GET" && request.method !== "HEAD") || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(answer(request));
});
