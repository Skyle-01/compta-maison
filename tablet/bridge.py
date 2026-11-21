"""Runs inside Pyodide, in the tablet's Web Worker: calls the unchanged backend in-process.

No uvicorn and no socket: a request becomes an ASGI scope handed straight to the FastAPI app.
`worker.mjs` calls `start` once, then `get` for each request.
"""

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


async def start(db_path: str) -> None:
    """Creates the app on the database file and runs its startup (`init_db`)."""
    global _app, _lifespan
    from app.main import create_app

    _app = create_app(Path(db_path))
    _lifespan = _app.router.lifespan_context(_app)
    await _lifespan.__aenter__()


async def get(path: str) -> tuple[int, list[list[str]], bytes]:
    """One GET request: (status, [[header name, value], ...], body)."""
    raw_path, _, query = path.partition("?")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": raw_path,
        "raw_path": raw_path.encode(),
        "query_string": query.encode(),
        "headers": [],
        "server": ("localhost", 80),
        "client": ("127.0.0.1", 0),
        "root_path": "",
    }
    request_sent = False
    status = 500
    headers: list[list[str]] = []
    body = bytearray()

    async def receive():
        nonlocal request_sent
        if not request_sent:
            request_sent = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status
        if message["type"] == "http.response.start":
            status = message["status"]
            headers.extend([k.decode("latin-1"), v.decode("latin-1")] for k, v in message["headers"])
        elif message["type"] == "http.response.body":
            body.extend(message.get("body", b""))

    await _app(scope, receive, send)
    return status, headers, bytes(body)
