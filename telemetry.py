"""Standard OTLP over HTTP. Never record the query string or observations."""

from collections import deque
from threading import Lock
from time import time_ns

from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.logs import SeverityNumber
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Span, StatusCode

REQUEST_WINDOW = 100


class Telemetry:
    def __init__(self, revision: str) -> None:
        resource = Resource.create({"vcs.ref.head.revision": revision, "service.version": revision})
        logs = LoggerProvider(resource=resource)
        logs.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
        self.events = logs.get_logger(__name__)

        tracing = TracerProvider(resource=resource)
        tracing.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
        self.tracer = tracing.get_tracer(__name__)

        reader = PeriodicExportingMetricReader(OTLPMetricExporter())
        self.metrics = MeterProvider(resource=resource, metric_readers=[reader])
        meter = self.metrics.get_meter(__name__)
        self.total = meter.create_counter("eta.estimates", unit="{request}")
        self.unavailable = meter.create_gauge(
            "eta.unavailable_ratio",
            unit="1",
            description=f"Fraction of unavailable estimates over the last {REQUEST_WINDOW} valid requests",
        )
        self.failures: deque[bool] = deque(maxlen=REQUEST_WINDOW)
        self.lock = Lock()

    def record(self, span: Span, status: int, outcome: str) -> None:
        failed = status >= 500
        tags = {"http.response.status_code": status, "estimate.outcome": outcome}
        if failed:
            tags["error.type"] = outcome
            span.set_status(StatusCode.ERROR)
        span.set_attributes(tags)
        self.events.emit(
            timestamp=time_ns(),
            severity_number=SeverityNumber.ERROR if failed else SeverityNumber.INFO,
            body=outcome,
            attributes=tags,
        )
        self.total.add(1, tags)
        if status != 400:
            with self.lock:
                self.failures.append(failed)
                self.unavailable.set(sum(self.failures) / len(self.failures))
