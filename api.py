"""WSGI interface. The live policy is a read-only file projected by the deployment."""

import json
from http import HTTPStatus
from os import environ
from pathlib import Path
from urllib.parse import parse_qs

from opentelemetry.trace import SpanKind

from estimate import Delivery, Policy, estimate
from telemetry import Telemetry

REVISION = Path(__file__).with_name("revision").read_text().strip()
POLICY = Path(environ["ESTIMATE_POLICY_FILE"])
TELEMETRY = Telemetry(REVISION)
MAX_PAIRS = 250
MINUTES_PER_DAY = 24 * 60


def history(query: str) -> list[Delivery]:
    rows = parse_qs(query, keep_blank_values=True, max_num_fields=MAX_PAIRS).get("delivery", [])
    deliveries = []
    for row in rows:
        age, duration = map(int, row.split(","))
        if age < 0 or not 0 < duration <= MINUTES_PER_DAY:
            raise ValueError("Invalid delivery")
        deliveries.append(Delivery(age, duration))
    return deliveries


def serve(request, start_response):
    def respond(status, data):
        headers = [
            ("Content-Type", "application/json"),
            ("Cache-Control", "no-store"),
            ("X-Release-Commit", REVISION),
        ]
        start_response(f"{status.value} {status.phrase}", headers)
        return [json.dumps(data).encode()]

    path = request["PATH_INFO"]
    if request["REQUEST_METHOD"] != "GET":
        return respond(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "Use GET"})
    if path == "/version":
        return respond(HTTPStatus.OK, {"commit": REVISION})
    if path not in {"/eta", "/policy"}:
        return respond(HTTPStatus.NOT_FOUND, {"error": "Unknown endpoint"})

    with TELEMETRY.tracer.start_as_current_span(
        "GET " + path, kind=SpanKind.SERVER, record_exception=False, set_status_on_exception=False
    ) as span:
        try:
            policy = Policy(POLICY.read_text().strip())
        except (OSError, ValueError):
            span.set_attribute("error.type", "policy_unreadable")
            if path == "/eta":
                TELEMETRY.record(span, 503, "policy_unreadable")
            return respond(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Policy unavailable"})
        if path == "/policy":
            return respond(HTTPStatus.OK, {"mode": policy})
        try:
            samples = history(request["QUERY_STRING"])
        except ValueError:
            TELEMETRY.record(span, 400, "invalid_input")
            return respond(HTTPStatus.BAD_REQUEST, {"error": "Expected age,duration in minutes"})

        result = estimate(samples, policy)
        if result.minutes is None:
            TELEMETRY.record(span, 503, result.outcome)
            return respond(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "No recent observations"})
        TELEMETRY.record(span, 200, result.outcome)
        return respond(HTTPStatus.OK, {"minutes": result.minutes})
