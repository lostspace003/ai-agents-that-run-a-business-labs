"""Send OpenTelemetry spans to Harbor's Application Insights (appi-harbor).

from common import tracing
tracing.setup()                                   # once, at the start of a runner
with tracing.invoke_agent("harbor-collections"):  # one span per agent run
    ...

python -m common.tracing --test                   # sends one test trace (agent harbor-selftest)
"""
import os, subprocess, sys
from contextlib import contextmanager
from opentelemetry import trace

from common.settings import settings, credential

tracer = trace.get_tracer("harbor")


def connection_string() -> str:
    """APPLICATIONINSIGHTS_CONNECTION_STRING, else the project's App Insights connection, else az."""
    if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
        return os.environ["APPLICATIONINSIGHTS_CONNECTION_STRING"]
    try:
        from azure.ai.projects import AIProjectClient
        project = AIProjectClient(endpoint=settings.FOUNDRY_PROJECT_ENDPOINT, credential=credential())
        return project.telemetry.get_application_insights_connection_string()
    except Exception:
        return subprocess.run(
            ["az", "resource", "show", "--subscription", settings.AZURE_SUBSCRIPTION_ID, "-g", settings.AZURE_RESOURCE_GROUP,
             "-n", settings.APPINSIGHTS_NAME, "--resource-type", "Microsoft.Insights/components",
             "--query", "properties.ConnectionString", "-o", "tsv"],
            capture_output=True, text=True, check=True, shell=sys.platform == "win32").stdout.strip()


def setup(service: str = "harbor-agents") -> None:
    from azure.monitor.opentelemetry import configure_azure_monitor
    os.environ.setdefault("OTEL_SERVICE_NAME", service)
    configure_azure_monitor(connection_string=connection_string())


@contextmanager
def invoke_agent(agent: str, **attributes):
    """The span the Foundry Traces tab and module 8's cost query look for."""
    with tracer.start_as_current_span(f"invoke_agent {agent}", kind=trace.SpanKind.CLIENT) as span:
        span.set_attribute("gen_ai.operation.name", "invoke_agent")
        span.set_attribute("gen_ai.agent.name", agent)
        for k, v in attributes.items():
            span.set_attribute(k, v)
        yield span


def record_chat(model: str, in_tokens: int, out_tokens: int) -> None:
    """A chat span with token usage, for code that calls a model without Agent Framework."""
    with tracer.start_as_current_span(f"chat {model}", kind=trace.SpanKind.CLIENT) as span:
        span.set_attribute("gen_ai.operation.name", "chat")
        span.set_attribute("gen_ai.request.model", model)
        span.set_attribute("gen_ai.usage.input_tokens", in_tokens)
        span.set_attribute("gen_ai.usage.output_tokens", out_tokens)


if __name__ == "__main__":
    if "--test" in sys.argv:
        setup()
        with invoke_agent("harbor-selftest") as span:
            record_chat(settings.FOUNDRY_MODEL, 10, 2)
            trace_id = format(span.get_span_context().trace_id, "032x")
        trace.get_tracer_provider().force_flush()
        print(f"sent test trace {trace_id} to {settings.APPINSIGHTS_NAME} (visible in 2-5 minutes)")
