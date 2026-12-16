"""Small helpers to read the dataset and write run results."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def load_emails() -> list[dict]:
    return json.loads((DATA / "emails.json").read_text(encoding="utf-8"))


def save_json(path: str, obj) -> Path:
    """save_json("out/triage_code_local.json", rows) - paths are relative to the repo root."""
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p
