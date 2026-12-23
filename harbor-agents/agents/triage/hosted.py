"""Ask the hosted agent harbor-triage-code (module 3.3) one question."""
import uuid
from functools import cache
from azure.ai.projects import AIProjectClient
from common.settings import PROJECT_ENDPOINT, credential

AGENT = "harbor-triage-code"
SESSION = uuid.uuid4().hex     # one session per run: the first call starts the container, the rest reuse it


@cache
def _openai():
    project = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential(), allow_preview=True)
    return project.get_openai_client(agent_name=AGENT)


def ask_hosted(text: str):
    """Returns (output_text, usage) from the hosted agent."""
    response = _openai().responses.create(input=text, extra_body={"agent_session_id": SESSION})
    return response.output_text, response.usage
