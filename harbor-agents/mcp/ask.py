"""Ask harbor-ops (a prompt agent with the harbor-tools toolbox) one question. Writes need your approval.

python -m mcp.ask "Which clients owe us money right now, and how much each?"
"""
import json, sys
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPTool, PromptAgentDefinition
from common.settings import PROJECT_ENDPOINT, MODEL, credential
from common.costmeter import CostMeter

TOOLBOX_URL = f"{PROJECT_ENDPOINT}/toolboxes/harbor-tools/mcp?api-version=v1"
READS = ["list_invoices", "get_invoice", "list_clients", "overdue", "inbox_stats"]
tool = MCPTool(server_label="toolbox", server_url=TOOLBOX_URL,      # toolbox tools are named harbor___<tool>
               require_approval={"always": {"tool_names": ["harbor___write_approval"]},   # the write waits for you
                                 "never": {"tool_names": [f"harbor___{t}" for t in READS]}},
               project_connection_id="harbor-tools-conn")
INSTRUCTIONS = ("You answer questions about Harbor Accounting's invoices and clients using the harbor tools. "
                "\"Owe us money\" means overdue client invoices: use overdue, and give per client the number "
                "of invoices, the total and the oldest days late. Amounts in dollars. Plain text, no markdown. "
                "Never send anything. "
                "Approval rows: by = \"harbor-ops\", reasons = [] when no problems were found; afterwards "
                "confirm the row in one sentence and say that nothing was paid or sent.")


def show_calls(output) -> int:
    calls = [item for item in output if item.type == "mcp_call"]
    for item in calls:
        print(f"  tool  {item.name}({item.arguments})")
    return len(calls)


with AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential(), allow_preview=True) as project:
    agent = project.agents.create_version(agent_name="harbor-ops",
        definition=PromptAgentDefinition(model=MODEL, tools=[tool], instructions=INSTRUCTIONS))
    with project.get_openai_client(agent_name=agent.name) as openai, CostMeter("ops") as meter:
        conv = openai.conversations.create()
        r = openai.responses.create(conversation=conv.id, input=sys.argv[1]); meter.add(r.usage)
        calls, approvals = show_calls(r.output), 0
        pending = []
        for item in r.output:
            if item.type == "mcp_approval_request":
                print(f"  APPROVAL  {item.name}  {item.arguments}")
                ok = input("  approve? (y/N) ").strip().lower() == "y"; approvals += ok
                pending.append({"type": "mcp_approval_response", "approve": ok,
                                "approval_request_id": item.id})
        if pending:                               # same conversation: the agent goes on after your answer
            r = openai.responses.create(conversation=conv.id, input=pending); meter.add(r.usage)
            calls += show_calls(r.output)
        print(r.output_text)
        print(meter.line_ops(calls, approvals))
