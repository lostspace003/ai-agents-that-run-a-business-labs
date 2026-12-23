"""Put the Harbor MCP server in a Foundry toolbox, harbor-tools.

python -m mcp.register_toolbox
"""
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPToolboxTool
from common.settings import PROJECT_ENDPOINT, settings, credential

project = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential(), allow_preview=True)
tb = project.toolboxes.create_version(
    name="harbor-tools",
    description="Harbor invoices, clients, inbox stats and approvals",
    tools=[MCPToolboxTool(
        server_label="harbor",
        server_url=settings.MCP_URL,                              # https://harbor-mcp.<env>.eastus2.azurecontainerapps.io/mcp
        require_approval="never",                         # the agent's MCP tool enforces approval per tool (ask.py)
        project_connection_id="harbor-mcp-conn",          # custom-keys connection carrying X-Harbor-Key
    )],
)
print(f"toolbox {tb.name} version {tb.version}")
print(f"{PROJECT_ENDPOINT}/toolboxes/{tb.name}/mcp?api-version=v1")
