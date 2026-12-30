"""Check a running estimator through its loopback HTTP endpoint."""

import argparse
import json
from http import HTTPStatus
from http.client import HTTPConnection

OK = HTTPStatus.OK
INVALID = HTTPStatus.BAD_REQUEST
CASES = (
    ("", OK, 30),
    ("delivery=120,30", OK, 30),
    ("delivery=120,47", OK, 30),
    ("delivery=60,67", OK, 30),
    ("delivery=59,67", OK, 67),
    ("delivery=80,36&delivery=10,24", OK, 24),
    ("delivery=10,24&delivery=35,20", OK, 22),
    ("delivery=0,27&delivery=60,17&delivery=59,37", OK, 32),
    ("delivery=72,37&delivery=83,41", OK, 30),
    ("delivery=broken", INVALID, None),
    ("delivery=-1,30", INVALID, None),
    ("delivery=0,0", INVALID, None),
    ("delivery=10,32&delivery=bad", INVALID, None),
)


def verify(port: int, revision: str | None) -> int:
    failures = 0
    for query, status, minutes in CASES:
        endpoint = "/eta?" + query if query else "/eta"
        client = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            client.request("GET", endpoint)
            response = client.getresponse()
            body = json.load(response)
            if revision and response.getheader("X-Release-Commit") != revision:
                raise RuntimeError("Tested the wrong deployed revision")
            valid = body == {"minutes": minutes} if minutes else bool(body.get("error"))
            if response.status != status or not valid:
                failures += 1
                print(endpoint, response.status, body)
        finally:
            client.close()
    print(f"{len(CASES) - failures}/{len(CASES)} checks passed")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    parser.add_argument("--revision", help="Require a matching X-Release-Commit response header")
    args = parser.parse_args()
    raise SystemExit(verify(args.port, args.revision))
