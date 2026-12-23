"""The portal build of module 2 in code: prompt agent harbor-triage, model gpt-5.4-mini, prompt.md.

python -m agents.triage.make_prompt_agent     # new version each run (v1, v2 ...), like Save in the portal
"""
from pathlib import Path
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition
from common.settings import PROJECT_ENDPOINT, MODEL, credential

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")

project = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential())
agent = project.agents.create_version(
    agent_name="harbor-triage",
    definition=PromptAgentDefinition(model=MODEL, instructions=PROMPT),
    description="Harbor Triage: labels inbox emails, drafts replies, never sends")
print(f"{agent.name} v{agent.version} · model {MODEL} · instructions {len(PROMPT.splitlines())} lines")
