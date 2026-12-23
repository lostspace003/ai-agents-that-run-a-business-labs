"""Triage: labels each inbox email and drafts replies to client questions.

This folder is also the hosted agent's zip root, where main.py says `from agent import build_agent`.
Adding the folder to sys.path makes that same import work from the repo (python -m agents.triage.main).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
