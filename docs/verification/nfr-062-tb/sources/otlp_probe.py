"""TB OTLP probe, revision 4 (rev4: on success, a second monotonic read brackets the wall read; recording only). One OTLP/gRPC metric Export per attempt, strictly sequential.
- Only one Export can be in flight: attempts are synchronous calls from a single thread, and an in-flight counter is asserted.
- Each attempt uses a brand-new channel (local subchannel pool, retries disabled, no shared connection state); the channel
  is closed before attempt() returns. The caller starts the next attempt SPACING after the previous attempt completed.
Acceptance = Export returned OK with zero rejected data points. A TCP connect or a forwarded port never counts."""
import time, grpc
from opentelemetry.proto.collector.metrics.v1 import metrics_service_pb2 as ms, metrics_service_pb2_grpc as msg
from opentelemetry.proto.metrics.v1 import metrics_pb2 as mp
from opentelemetry.proto.common.v1 import common_pb2 as cp
from opentelemetry.proto.resource.v1 import resource_pb2 as rp

TIMEOUT_S, SPACING_S = 0.040, 0.005
OPTS = [("grpc.use_local_subchannel_pool", 1), ("grpc.enable_retries", 0),
        ("grpc.initial_reconnect_backoff_ms", 1), ("grpc.min_reconnect_backoff_ms", 1), ("grpc.max_reconnect_backoff_ms", 1)]
_inflight = 0; max_inflight = 0
def _kv(k, v): return cp.KeyValue(key=k, value=cp.AnyValue(string_value=str(v)))
def request(service, metric, trial, attempt):
    dp = mp.NumberDataPoint(time_unix_nano=time.time_ns(), as_int=int(attempt), attributes=[_kv("trial", trial), _kv("attempt", attempt)])
    rm = mp.ResourceMetrics(resource=rp.Resource(attributes=[_kv("service.name", service)]),
                            scope_metrics=[mp.ScopeMetrics(metrics=[mp.Metric(name=metric, gauge=mp.Gauge(data_points=[dp]))])])
    return ms.ExportMetricsServiceRequest(resource_metrics=[rm])
def attempt(addr, req, timeout_s=TIMEOUT_S):
    """Returns dict: ok, status, rejected, and monotonic/wall instants: create (before channel creation), send (just before
    Export), recv (Export returned or failed), done (channel closed = attempt complete)."""
    global _inflight, max_inflight
    c = time.monotonic_ns()
    ch = grpc.insecure_channel(addr, options=OPTS)
    try:
        stub = msg.MetricsServiceStub(ch)
        _inflight += 1; max_inflight = max(max_inflight, _inflight)
        assert _inflight == 1, "more than one Export in flight"
        sw, sm = time.time_ns(), time.monotonic_ns()
        try:
            resp = stub.Export(req, timeout=timeout_s, wait_for_ready=False)
            rm, rw = time.monotonic_ns(), time.time_ns(); rm2 = time.monotonic_ns()   # rev4: bracket the wall read
            rej = resp.partial_success.rejected_data_points if resp.HasField("partial_success") else 0
            ok, status = rej == 0, "OK"
        except grpc.RpcError as e:
            rm, rw = time.monotonic_ns(), time.time_ns(); rm2 = time.monotonic_ns(); ok, status, rej = False, e.code().name, None
        finally:
            _inflight -= 1
    finally:
        ch.close()
    d = time.monotonic_ns()
    return {"ok": ok, "status": status, "rejected": rej, "create_mono": c, "send_mono": sm, "recv_mono": rm, "done_mono": d,
            "send_wall": sw, "recv_wall": rw, "recv_mono2": rm2}
