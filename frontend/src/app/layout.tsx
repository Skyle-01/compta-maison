import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { Suspense } from "react";
import DataDirGate from "@/components/DataDirGate";
import { FiltersProvider } from "@/components/FiltersProvider";
import Nav from "@/components/Nav";
import TabletDatabaseGate from "@/components/TabletDatabaseGate";
import TabletServiceWorker from "@/components/TabletServiceWorker";
import { IS_TABLET } from "@/lib/tablet/target";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "compta",
  description: "Household accounting",
  // Tablet build only: what lets the tablet install the app on its home screen (name, icon, full
  // screen). The files are copied next to the export by tablet/build-assets.mjs.
  ...(IS_TABLET && { manifest: "/tablet/app.webmanifest", icons: { apple: "/tablet/icons/icon-180.png" } }),
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="fr"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <TabletServiceWorker />
        <header className="border-b border-zinc-200 bg-white print:hidden">
          <Nav />
        </header>
        <main className="mx-auto w-full max-w-5xl flex-1 px-6 py-8 print:max-w-none print:p-0">
          {/* useSearchParams (the links' ?month= / ?account=) needs a Suspense boundary. */}
          <Suspense>
            <TabletDatabaseGate>
              <DataDirGate>
                <FiltersProvider>{children}</FiltersProvider>
              </DataDirGate>
            </TabletDatabaseGate>
          </Suspense>
        </main>
      </body>
    </html>
  );
}
