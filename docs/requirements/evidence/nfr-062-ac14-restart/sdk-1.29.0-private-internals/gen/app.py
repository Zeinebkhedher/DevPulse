import os, random, time
import grpc
from opentelemetry import metrics
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
import opentelemetry.exporter.otlp.proto.grpc.exporter as base
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2_grpc import MetricsServiceStub
BOUNDED = os.environ.get("BOUNDED") == "1"
if BOUNDED:
    # Bounded in-call retries: delays 1 s then 2 s, then give up (the next 10 s export carries the cumulative data).
    base._create_exp_backoff_generator = lambda max_value: iter([1, 2, max_value])
    exporter = OTLPMetricExporter(endpoint="collector:4317", insecure=True, timeout=5)
    # Bounded transport reconnect backoff: 1 s initial, 5 s maximum.
    exporter._client = MetricsServiceStub(grpc.insecure_channel("collector:4317", options=[
        ("grpc.initial_reconnect_backoff_ms", 1000), ("grpc.min_reconnect_backoff_ms", 1000), ("grpc.max_reconnect_backoff_ms", 5000)]))
else:
    exporter = OTLPMetricExporter(endpoint="collector:4317", insecure=True)   # SDK defaults
print(f"BOUNDED={BOUNDED}", flush=True)
reader = PeriodicExportingMetricReader(exporter, export_interval_millis=10000)
metrics.set_meter_provider(MeterProvider(resource=Resource.create({"service.name": os.environ["SVC"]}), metric_readers=[reader]))
m = metrics.get_meter("demo"); req = m.create_counter("http.server.requests"); lat = m.create_histogram("http.server.duration", unit="ms")
while True:
    req.add(1, {"route": "/x"}); lat.record(random.uniform(5, 50), {"route": "/x"}); time.sleep(random.uniform(0.2, 1.0))
