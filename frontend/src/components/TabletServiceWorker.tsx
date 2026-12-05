"use client";

import { useEffect } from "react";
import { IS_TABLET } from "@/lib/tablet/target";
import { registerServiceWorker } from "@/lib/tablet/serviceWorker";

/** Tablet build only: makes the app open offline by registering the service worker. Shows nothing. */
export default function TabletServiceWorker() {
  useEffect(() => {
    if (IS_TABLET) void registerServiceWorker();
  }, []);
  return null;
}
