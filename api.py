"""Loopback HTTP interface for a delivery estimate, using the Python standard library."""

import json
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from estimate import Delivery, estimate_minutes


def history(query: str) -> list[Delivery]:
    rows = parse_qs(query, keep_blank_values=True).get("delivery", [])
    deliveries = []
    for row in rows:
        age, duration = map(int, row.split(","))
        if age < 0 or duration <= 0:
            raise ValueError("Invalid delivery")
        deliveries.append(Delivery(age, duration))
    return deliveries


def serve(environ, start_response):
    def respond(status, data):
        start_response(status, [("Content-Type", "application/json")])
        return [json.dumps(data).encode()]

    if environ["PATH_INFO"] != "/eta":
        return respond("404 Not Found", {"error": "Use /eta"})
    try:
        samples = history(environ["QUERY_STRING"])
    except ValueError:
        return respond("400 Bad Request", {"error": "Expected age,duration in minutes"})

    return respond("200 OK", {"minutes": estimate_minutes(samples)})


if __name__ == "__main__":
    with make_server("127.0.0.1", 0, serve) as server:
        print(f"http://127.0.0.1:{server.server_port}/eta", flush=True)
        server.serve_forever()
