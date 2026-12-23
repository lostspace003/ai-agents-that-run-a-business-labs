"""The hosted door: Foundry runs this file. POST /responses on port 8088.

python -m agents.triage.main      # the same server on your laptop
"""
from dotenv import load_dotenv
from agent_framework_foundry_hosting import ResponsesHostServer
from agent import build_agent          # flat import: the zip root is this folder

load_dotenv()

if __name__ == "__main__":
    ResponsesHostServer(build_agent()).run()
