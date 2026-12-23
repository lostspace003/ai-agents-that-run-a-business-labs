"""The Triage agent in code: the same prompt.md and model as the portal agent, now in git."""
from pathlib import Path
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from common.settings import PROJECT_ENDPOINT, MODEL, credential

PROMPT = (Path(__file__).parent / "prompt.md").read_text(encoding="utf-8")


def build_agent(model: str = MODEL) -> Agent:
    client = FoundryChatClient(project_endpoint=PROJECT_ENDPOINT, model=model,
                               credential=credential())
    return Agent(client=client, name="harbor-triage-code", instructions=PROMPT,
                 default_options={"store": False})


def render(email: dict) -> str:
    """Same lines as run_portal.render: what the model sees."""
    files = ", ".join(a.split("/")[-1] for a in email["attachments"]) or "none"
    return (f"From: {email['from_name']} <{email['from']}>\nSubject: {email['subject']}\n"
            f"Attachments: {files}\n\n{email['body']}")
