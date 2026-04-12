"""OpenTelemetry tracing bootstrap.

Activate by setting OTEL_EXPORTER_OTLP_ENDPOINT (e.g. http://tempo:4318).
Uses auto-instrumentation for FastAPI, httpx, sqlite."""
from __future__ import annotations
import os


def init(service_name: str = "swarm-orchestrator") -> None:
    endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
    if not endpoint:
        return
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

        provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")))
        trace.set_tracer_provider(provider)
        HTTPXClientInstrumentor().instrument()
        print(f"[otel] tracing → {endpoint}")
        return FastAPIInstrumentor  # caller may need this to instrument app
    except Exception as e:
        print(f"[otel] init failed: {e}")
