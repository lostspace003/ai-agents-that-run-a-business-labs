"""Harbor settings: everything comes from the .env file at the repo root.

python -m common.settings --check     # pings the project with your az login
"""
import os, sys
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


class Settings:
    FOUNDRY_PROJECT_ENDPOINT = os.getenv("FOUNDRY_PROJECT_ENDPOINT", "")
    FOUNDRY_MODEL = os.getenv("FOUNDRY_MODEL") or os.getenv("AZURE_AI_MODEL_DEPLOYMENT_NAME", "gpt-5.4-mini")
    OPENAI_V1_ENDPOINT = os.getenv("OPENAI_V1_ENDPOINT") or os.getenv("FOUNDRY_OPENAI_BASE", "")
    CHEAP_MODEL = os.getenv("CHEAP_MODEL", "gpt-5.4-mini")
    REASONING_MODEL = os.getenv("REASONING_MODEL", "gpt-5.4")
    JUDGE_MODEL = os.getenv("JUDGE_MODEL", "gpt-5.4")
    MCP_URL = os.getenv("MCP_URL", "http://localhost:8000/mcp")
    HARBOR_MCP_KEY = os.getenv("HARBOR_MCP_KEY", "")
    MCP_TOOLBOX_URL = os.getenv("MCP_TOOLBOX_URL", "")
    THRESHOLD = float(os.getenv("THRESHOLD", "500"))
    TEAMS_WORKFLOW_URL = os.getenv("TEAMS_WORKFLOW_URL", "")
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
    AZURE_SUBSCRIPTION_ID = os.getenv("AZURE_SUBSCRIPTION_ID", "")
    AZURE_RESOURCE_GROUP = os.getenv("AZURE_RESOURCE_GROUP", "")
    AZURE_TENANT_ID = os.getenv("AZURE_TENANT_ID", "")
    APPINSIGHTS_NAME = os.getenv("APPINSIGHTS_NAME", "")
    APPINSIGHTS_RESOURCE_ID = (f"/subscriptions/{AZURE_SUBSCRIPTION_ID}/resourceGroups/{AZURE_RESOURCE_GROUP}"
                               f"/providers/Microsoft.Insights/components/{APPINSIGHTS_NAME}")

    @property
    def endpoint(self) -> str:          # short name used in run_portal.py
        return self.FOUNDRY_PROJECT_ENDPOINT


settings = SETTINGS = Settings()
PROJECT_ENDPOINT, MODEL = settings.FOUNDRY_PROJECT_ENDPOINT, settings.FOUNDRY_MODEL


def credential():
    """Your az login. With AZURE_TENANT_ID set, az uses the account of AZURE_SUBSCRIPTION_ID
    (for laptops signed in to several tenants); otherwise DefaultAzureCredential."""
    from azure.identity import AzureCliCredential, DefaultAzureCredential
    if settings.AZURE_TENANT_ID:
        return AzureCliCredential(subscription=settings.AZURE_SUBSCRIPTION_ID)
    return DefaultAzureCredential()


def check() -> int:
    from azure.identity import get_bearer_token_provider
    from openai import OpenAI
    from azure.ai.projects import AIProjectClient
    steps = []
    try:
        assert settings.FOUNDRY_PROJECT_ENDPOINT.startswith("https://") and "/api/projects/" in settings.FOUNDRY_PROJECT_ENDPOINT
        steps.append("endpoint ok")
        cred = credential()
        cred.get_token("https://ai.azure.com/.default")
        client = OpenAI(base_url=settings.OPENAI_V1_ENDPOINT,
                        api_key=get_bearer_token_provider(cred, "https://ai.azure.com/.default"))
        client.responses.create(model=settings.FOUNDRY_MODEL, input="Reply with: ok", max_output_tokens=16)
        steps.append(f"model {settings.FOUNDRY_MODEL}")
        steps.append("credential ok (az login)")
        project = AIProjectClient(endpoint=settings.FOUNDRY_PROJECT_ENDPOINT, credential=cred)
        project.telemetry.get_application_insights_connection_string()
        steps.append("app insights connected")
    except Exception as e:
        print(" · ".join(steps + [f"FAILED after {len(steps)} checks: {type(e).__name__}: {str(e)[:160]}"]))
        return 1
    print(" · ".join(steps))
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    print(f"endpoint {settings.FOUNDRY_PROJECT_ENDPOINT} · model {settings.FOUNDRY_MODEL}")
