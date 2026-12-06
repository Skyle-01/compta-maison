"use client";

import { useEffect, useState } from "react";
import { IS_TABLET } from "@/lib/tablet/target";
import { registerServiceWorker } from "@/lib/tablet/serviceWorker";

/** Tablet build only: makes the app open offline by registering the service worker. Shows nothing,
 *  except a banner once a new build is installed: it takes over only after the app is closed. */
export default function TabletServiceWorker() {
  const [updateWaiting, setUpdateWaiting] = useState(false);
  useEffect(() => {
    if (IS_TABLET) void registerServiceWorker(() => setUpdateWaiting(true));
  }, []);
  if (!updateWaiting) return null;
  return (
    <p role="status" className="bg-amber-50 px-6 py-2 text-center text-sm text-amber-900 print:hidden">
      Une nouvelle version de l&apos;application est prête : fermez l&apos;application (faites-la glisser hors du
      sélecteur d&apos;applications), puis rouvrez-la.
    </p>
  );
}
