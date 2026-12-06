import { errorMessage } from "@/lib/api";
import type { ServiceWorkerState, StoredCache } from "./diagnostics";

// The offline service worker (tablet/sw.js, copied to the root of the export as /sw.js).
const SERVICE_WORKER_URL = "/sw.js";
const CACHE_PREFIX = "compta-";
// Set by the diagnostics page: the owner's way out of a faulty service worker.
const DISABLED_KEY = "compta:service-worker-off";

let lastError: string | null = null;

function isDisabled(): boolean {
  try {
    return localStorage.getItem(DISABLED_KEY) === "1";
  } catch {
    return false;
  }
}

/** Registers the service worker at each page load (a no-op when the browser has none, or when the
 *  owner removed it from the diagnostics page). Failures are kept for that page: there is no console.
 *  `onUpdateWaiting` is called when a new build is installed and waits for the app to be closed. */
export async function registerServiceWorker(onUpdateWaiting?: () => void): Promise<void> {
  if (!("serviceWorker" in navigator) || isDisabled()) return;
  try {
    const registration = await navigator.serviceWorker.register(SERVICE_WORKER_URL);
    if (registration.waiting) onUpdateWaiting?.();
    // A failed install (a file that could not be downloaded) only shows as a worker that ends up
    // "redundant". A new build is found later, so watch the workers that appear after the first one too.
    const watch = (worker: ServiceWorker | null) =>
      worker?.addEventListener("statechange", () => {
        if (worker.state === "redundant") lastError = "L'installation hors ligne a échoué (un fichier n'a pas pu être téléchargé).";
        // Installed while another build is in charge: it waits. The first install has no other build.
        if (worker.state === "installed" && registration.active) onUpdateWaiting?.();
      });
    watch(registration.installing);
    registration.addEventListener("updatefound", () => watch(registration.installing));
  } catch (e) {
    lastError = errorMessage(e);
  }
}

async function cachesOfApp(): Promise<StoredCache[]> {
  const names = (await caches.keys()).filter((name) => name.startsWith(CACHE_PREFIX)).sort();
  return Promise.all(names.map(async (name) => ({ name, files: (await (await caches.open(name)).keys()).length })));
}

export async function serviceWorkerState(): Promise<ServiceWorkerState> {
  if (!("serviceWorker" in navigator)) return { supported: false };
  const registration = await navigator.serviceWorker.getRegistration();
  return {
    supported: true,
    disabled: isDisabled(),
    active: !!registration?.active,
    installing: !!registration?.installing,
    waiting: !!registration?.waiting,
    controlling: !!navigator.serviceWorker.controller,
    caches: await cachesOfApp(),
    lastError,
  };
}

/** Removes the service worker and its caches, and keeps it off at the next page loads, or puts it
 *  back. Returns the new "disabled" value. */
export async function toggleServiceWorker(): Promise<boolean> {
  const disable = !isDisabled();
  if (disable) {
    localStorage.setItem(DISABLED_KEY, "1");
    await (await navigator.serviceWorker.getRegistration())?.unregister();
    for (const name of await caches.keys()) if (name.startsWith(CACHE_PREFIX)) await caches.delete(name);
  } else {
    localStorage.removeItem(DISABLED_KEY);
    await registerServiceWorker();
  }
  return disable;
}
