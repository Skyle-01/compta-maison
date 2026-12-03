// The tablet's database file, kept in the origin-private file system (OPFS) so it survives a
// restart of the app. Runs in the Worker only: `createSyncAccessHandle` exists nowhere else.
//
// An interrupted write must never leave a half-written database, and OPFS has no rename known to
// work on Safari. So a new database is written under a new name, read back, and only then made
// current by rewriting a tiny pointer file; the old file is deleted last. A crash at any step
// leaves the previous database whole (and at worst an orphan file, removed by the next save).
// The pointer is overwritten in one write and never emptied first: every database name has the
// same length, so there is no moment where it reads as "no database".

// Exported for the desktop check, which plants a stored database of another version.
export const POINTER_FILE = "current-database.txt";
export const DATABASE_PREFIX = "compta-";

async function writeWholeFile(dir, name, bytes) {
  const handle = await dir.getFileHandle(name, { create: true });
  const access = await handle.createSyncAccessHandle();
  try {
    access.write(bytes, { at: 0 });
    access.truncate(bytes.length);
    access.flush();
  } finally {
    access.close();
  }
}

/** The file name the pointer names, or null when no database was ever saved (or the pointer is unreadable). */
async function readPointer(dir) {
  try {
    const handle = await dir.getFileHandle(POINTER_FILE);
    return (await (await handle.getFile()).text()).trim() || null;
  } catch (e) {
    if (e.name === "NotFoundError") return null;
    throw e;
  }
}

/** The current database file, or null when none was loaded yet. */
async function currentFile(dir) {
  const name = await readPointer(dir);
  if (!name) return null;
  try {
    return await (await dir.getFileHandle(name)).getFile();
  } catch (e) {
    // A pointer to a file that is gone counts as no database: the app asks for one again.
    if (e.name === "NotFoundError" || e.name === "TypeMismatchError") return null;
    throw e;
  }
}

export async function hasDatabase() {
  return (await currentFile(await navigator.storage.getDirectory())) !== null;
}

/** The bytes of the current database, or null when none was loaded yet. */
export async function readDatabase() {
  const file = await currentFile(await navigator.storage.getDirectory());
  return file ? new Uint8Array(await file.arrayBuffer()) : null;
}

/** Makes `bytes` the current database. Throws, leaving the previous one current, if the copy cannot be read back whole. */
export async function saveDatabase(bytes) {
  const dir = await navigator.storage.getDirectory();
  const name = `${DATABASE_PREFIX}${Date.now()}.db`;

  await writeWholeFile(dir, name, bytes);
  const written = await (await dir.getFileHandle(name)).getFile();
  const readBack = new Uint8Array(await written.arrayBuffer());
  if (readBack.length !== bytes.length || readBack.some((value, i) => value !== bytes[i])) {
    await dir.removeEntry(name);
    throw new Error("La base n'a pas pu être enregistrée entièrement sur la tablette.");
  }

  await writeWholeFile(dir, POINTER_FILE, new TextEncoder().encode(name));

  for await (const entry of dir.keys()) {
    if (entry.startsWith(DATABASE_PREFIX) && entry !== name) await dir.removeEntry(entry).catch(() => {});
  }
}
