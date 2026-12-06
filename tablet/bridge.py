"""Runs inside Pyodide, in the tablet's Web Worker: calls the unchanged backend in-process.

No uvicorn and no socket: a request becomes an ASGI scope handed straight to the FastAPI app.
`worker.mjs` calls `start` once, then `request` for each request, and `check_database` on a file the
owner wants to load.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import anyio.to_thread


# Pyodide has no threads. FastAPI sends every plain `def` route to anyio's thread pool, which
# cannot start here ("can't start new thread"), so the work runs inline: the Worker handles one
# request at a time anyway.
async def _run_inline(func, *args, abandon_on_cancel=False, cancellable=None, limiter=None):
    return func(*args)


anyio.to_thread.run_sync = _run_inline

_app = None
_lifespan = None

# Scratch file in Pyodide's in-memory file system where `check_database` builds the reference schema.
_REFERENCE_DB = "/data/reference.db"


async def start(db_path: str) -> None:
    """Creates the app on the database file and runs its startup (`init_db`)."""
    global _app, _lifespan
    from app.main import create_app

    _app = create_app(Path(db_path))
    _lifespan = _app.router.lifespan_context(_app)
    await _lifespan.__aenter__()


async def request(
    method: str, path: str, body: str | None = None, content_type: str | None = None
) -> tuple[int, list[list[str]], bytes]:
    """One request: (status, [[header name, value], ...], body). `body` is the text of a JSON body."""
    raw_path, _, query = path.partition("?")
    payload = body.encode() if body else b""
    headers_in = [(b"content-type", content_type.encode())] if content_type else []
    if payload:
        headers_in.append((b"content-length", str(len(payload)).encode()))
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": raw_path,
        "raw_path": raw_path.encode(),
        "query_string": query.encode(),
        "headers": headers_in,
        "server": ("localhost", 80),
        "client": ("127.0.0.1", 0),
        "root_path": "",
    }
    request_sent = False
    status = 500
    headers: list[list[str]] = []
    response_body = bytearray()

    async def receive():
        nonlocal request_sent
        if not request_sent:
            request_sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
            headers.extend([k.decode("latin-1"), v.decode("latin-1")] for k, v in message["headers"])
        elif message["type"] == "http.response.body":
            response_body.extend(message.get("body", b""))

    await _app(scope, receive, send)
    return status, headers, bytes(response_body)


def _schema(conn: sqlite3.Connection) -> dict[str, list[str]]:
    """Every table and view with its column names; SQLite's own tables are left out."""
    names = [
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    return {
        name: [row[0] for row in conn.execute("SELECT name FROM pragma_table_info(?)", (name,))]
        for name in names
    }


def check_database(path: str) -> str | None:
    """None when `path` is a compta database with the schema of this code, else the French reason.

    The reference schema is built by the same `init_db` the app runs at start, so there is no
    second copy of it to keep in step. A file of another version is refused, never migrated.
    """
    try:
        with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True)) as conn:
            if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                return "Le fichier de base de données est abîmé. Copiez de nouveau compta.db depuis le PC."
            found = _schema(conn)
    except sqlite3.DatabaseError:
        return "Ce fichier n'est pas une base SQLite. Choisissez le fichier compta.db copié depuis le PC."

    from app.db import init_db

    reference = Path(_REFERENCE_DB)
    reference.unlink(missing_ok=True)
    try:
        init_db(reference)
        with closing(sqlite3.connect(reference)) as conn:
            expected = _schema(conn)
    finally:
        reference.unlink(missing_ok=True)

    if found != expected:
        return (
            "Cette base ne correspond pas à la version de l'application "
            "(tables ou colonnes différentes). Copiez compta.db depuis un PC où l'application est à jour."
        )
    return None
