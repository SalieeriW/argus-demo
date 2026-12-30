"""Deploy the original WSGI endpoint. Expose deployment identity to a trusted ingress."""

import json
import logging
from collections.abc import Iterable
from pathlib import Path
from traceback import extract_tb
from types import TracebackType
from wsgiref.types import StartResponse, WSGIEnvironment

from api import serve

ROOT = Path(__file__).parent
VERSION = (ROOT / "identity.json").read_bytes()
REVISION = ("X-Release-Commit", json.loads(VERSION)["commit"])
JSON = ("Content-Type", "application/json")


def app(environ: WSGIEnvironment, start_response: StartResponse) -> Iterable[bytes]:
    if environ["PATH_INFO"] == "/version":
        start_response("200 OK", [JSON, REVISION])
        return [VERSION]

    def respond(status: str, headers: list[tuple[str, str]]) -> object:
        return start_response(status, [*headers, REVISION])

    try:
        return serve(environ, respond)
    except Exception as error:  # noqa: BLE001 - redact every unhandled request failure
        name = type(error).__name__
        logging.getLogger("gunicorn.error").error("Request failed (%s)", name)
        fields = [JSON, REVISION, ("X-Error-Class", name)]
        if site := local_site(error.__traceback__):
            fields.append(("X-Error-Site", site))
        start_response("500 Internal Server Error", fields)
        return [b'{"error":"Estimate failed"}']


def local_site(trace: TracebackType | None) -> str | None:
    for frame in reversed(extract_tb(trace)):
        source = Path(frame.filename)
        if source.parent == ROOT:
            return f"{source.name}:{frame.lineno}"
    return None
