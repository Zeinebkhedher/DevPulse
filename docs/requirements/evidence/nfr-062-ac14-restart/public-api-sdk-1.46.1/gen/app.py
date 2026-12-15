"""Public-API-only demo-service stand-in for the D58 experiment. No SDK internals are touched."""
import os, random, time
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

# D58 (proposed), public options only:
#  - timeout=5: total deadline in seconds for one export, including all retries (SDK 1.46.1 semantics)
#  - channel_options: documented gRPC core channel arguments capping the reconnect backoff at 5 s
exporter = OTLPMetricExporter(
    endpoint="collector:4317",
    insecure=True,
    timeout=5,
    channel_options=(
        ("grpc.initial_reconnect_backoff_ms", 1000),
        ("grpc.min_reconnect_backoff_ms", 1000),
        ("grpc.max_reconnect_backoff_ms", 5000),
    ),
)
reader = PeriodicExportingMetricReader(exporter, export_interval_millis=10000)   # FR-003: 10 s
metrics.set_meter_provider(MeterProvider(resource=Resource.create({"service.name": os.environ["SVC"]}), metric_readers=[reader]))
m = metrics.get_meter("demo"); req = m.create_counter("http.server.requests"); lat = m.create_histogram("http.server.duration", unit="ms")
print("D58-public config active", flush=True)
while True:
    req.add(1, {"route": "/x"}); lat.record(random.uniform(5, 50), {"route": "/x"}); time.sleep(random.uniform(0.2, 1.0))
