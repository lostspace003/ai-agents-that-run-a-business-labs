"""Deploy Triage as the hosted agent harbor-triage-code: a zip of this folder, no Docker.

python -m agents.triage.deploy                       # a new version with gpt-5.4-mini
"""
import argparse, hashlib, io, json, time, zipfile
from pathlib import Path
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointConfig, CodeConfiguration, FixedRatioVersionSelectionRule, HostedAgentDefinition,
    ProtocolConfiguration, ProtocolVersionRecord, ResponsesProtocolConfiguration, VersionSelector)
from agents.triage.agent import render
from common.data import load_emails
from common.settings import ROOT, PROJECT_ENDPOINT, MODEL, credential

AGENT, ZIP = "harbor-triage-code", ROOT / "build" / "triage-agent.zip"
HERE = Path(__file__).parent
FILES = {"main.py": HERE / "main.py", "agent.py": HERE / "agent.py", "prompt.md": HERE / "prompt.md",
         "requirements.txt": HERE / "requirements.txt", "common/__init__.py": ROOT / "common/__init__.py",
         "common/settings.py": ROOT / "common/settings.py"}


def build_zip() -> bytes:
    ZIP.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in FILES.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), path.read_bytes())  # fixed date: same code, same sha
    data = ZIP.read_bytes()
    print(f"Zipping agents/triage + common -> build/{ZIP.name} ({len(FILES)} files, {len(data) / 1024:.0f} KB)")
    return data


def main(model: str, note: str):
    data = build_zip(); sha = hashlib.sha256(data).hexdigest()
    print(f"sha256 {sha[:6]}…{sha[-4:]}")
    project = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential(), allow_preview=True)
    code = io.BytesIO(data); code.name = ZIP.name
    created = project.agents.create_version_from_code(
        agent_name=AGENT,
        definition=HostedAgentDefinition(
            cpu="1", memory="2Gi",
            code_configuration=CodeConfiguration(runtime="python_3_13",
                entry_point=["python", "main.py"], dependency_resolution="remote_build"),
            protocol_versions=[ProtocolVersionRecord(protocol="responses", version="2.0.0")],
            environment_variables={"FOUNDRY_MODEL": model, "PYTHONNOUSERSITE": "1", "TRIAGE_NOTE": note}),
        code=code, code_zip_sha256=sha, metadata={"note": note},
        description=f"Harbor Triage, Agent Framework, code deployment ({note})")
    print(f"Created version {created.version}")

    while True:                                   # poll until active
        v = project.agents.get_version(agent_name=AGENT, agent_version=created.version)
        print(f"Status: {v['status']}", flush=True)
        if v["status"] == "active": break
        if v["status"] == "failed": raise SystemExit(json.dumps(v.get("error"), default=str))
        time.sleep(10)

    project.agents.update_details(agent_name=AGENT, agent_endpoint=AgentEndpointConfig(
        version_selector=VersionSelector(version_selection_rules=[
            FixedRatioVersionSelectionRule(agent_version=created.version, traffic_percentage=100)]),
        protocol_configuration=ProtocolConfiguration(responses=ResponsesProtocolConfiguration())))
    print(f"Agent endpoint -> version {created.version} (100 %)")

    openai = project.get_openai_client(agent_name=AGENT)
    answer = openai.responses.create(input=render(load_emails()[5])).output_text
    print(f"Smoke test (email 6) -> {answer}")
    print(f"Open: Build > Agents > {AGENT} > Playground")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", default=MODEL)
    p.add_argument("--note", default="mini")
    a = p.parse_args(); main(a.model, a.note)
