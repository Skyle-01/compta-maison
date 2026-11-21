import { readdirSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

// Screenshots of the guide live in docs/img (shown on GitHub too); only plain png names are served.
const IMG_DIR = join(process.cwd(), "..", "docs", "img");

// Prerendered at build time: a static export (the tablet build) cannot serve a route on demand.
export const dynamic = "force-static";
export const dynamicParams = false;

export function generateStaticParams() {
  return readdirSync(IMG_DIR)
    .filter((file) => /^[a-z0-9-]+\.png$/.test(file))
    .map((file) => ({ name: file }));
}

export async function GET(_req: Request, { params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  if (!/^[a-z0-9-]+\.png$/.test(name)) return new Response("Introuvable", { status: 404 });
  try {
    const png = await readFile(join(IMG_DIR, name));
    return new Response(png, { headers: { "Content-Type": "image/png" } });
  } catch {
    return new Response("Introuvable", { status: 404 });
  }
}
