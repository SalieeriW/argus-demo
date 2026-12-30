"""Verify the shipped container over loopback. Keep the workload entirely disposable."""

import argparse
import json
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from http import HTTPStatus
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from build import Source, assemble

BIND = "127.0.0.1"
STARTUP_SECONDS = 30
POLL_SECONDS = 0.25


def docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], text=True).strip()


@contextmanager
def serve(image: str) -> Iterator[str]:
    token = docker(
        "run",
        "--rm",
        "--detach",
        "--read-only",
        "--security-opt=no-new-privileges",
        "--cap-drop=ALL",
        "--tmpfs=/tmp:noexec,nosuid,nodev",
        "-p",
        f"{BIND}::8000",
        image,
    )
    try:
        yield f"http://{docker('port', token, '8000/tcp')}"
    finally:
        docker("stop", token)


def require(url: str, expected: object, revision: str) -> None:
    with urlopen(url, timeout=STARTUP_SECONDS) as response:
        if response.headers["X-Release-Commit"] != revision or json.load(response) != expected:
            raise ValueError(f"Unexpected revision or response on {url}")


def verify(origin: str, revision: str, version: str) -> None:
    deadline = monotonic() + STARTUP_SECONDS
    while True:
        try:
            require(
                f"{origin}/version",
                dict(commit=revision, runtime=revision, version=version),
                revision,
            )
            break
        except (URLError, ConnectionError):
            if monotonic() >= deadline:
                raise
            sleep(POLL_SECONDS)
    require(f"{origin}/eta", {"minutes": 30}, revision)
    require(f"{origin}/eta?delivery=10,24&delivery=35,20", {"minutes": 22}, revision)
    require(f"{origin}/eta?delivery=120,30", {"minutes": 30}, revision)
    try:
        urlopen(f"{origin}/eta?delivery=-1,1", timeout=STARTUP_SECONDS).close()
    except HTTPError as error:
        if error.code == HTTPStatus.BAD_REQUEST:
            return
        raise
    raise ValueError("An invalid age must be rejected")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("revision")
    args = parser.parse_args()
    revision = Source(args.repository).resolve(args.revision)
    image = assemble(args.repository, revision, "delivery-estimator-test")
    with serve(image) as origin:
        verify(origin, revision, image.rsplit(":", 1)[-1])
    print(f"Verified the container for {revision}")


if __name__ == "__main__":
    main()
