"""Run the portal agent harbor-triage on Harbor's inbox, one fresh call per email.

python -m agents.triage.run_portal --limit 40
"""
import argparse, json
from azure.ai.projects import AIProjectClient
from common.settings import SETTINGS, credential
from common.costmeter import CostMeter
from common.data import load_emails, save_json


def render(email: dict) -> str:
    """What the agent sees: sender, subject, attachments, body."""
    files = ", ".join(a.split("/")[-1] for a in email["attachments"]) or "none"
    return (f"From: {email['from_name']} <{email['from']}>\nSubject: {email['subject']}\n"
            f"Attachments: {files}\n\n{email['body']}")


def parse(text: str) -> dict:
    """The JSON object, even if the model wrapped it in a code fence."""
    return json.loads(text.strip().removeprefix("```json").strip("`\n "))


def main(limit: int):
    project = AIProjectClient(endpoint=SETTINGS.endpoint, credential=credential(), allow_preview=True)
    openai = project.get_openai_client(agent_name="harbor-triage")
    emails = load_emails()[:limit]
    rows, ok, missed, wrong = [], 0, 0, []

    with CostMeter("triage_portal") as meter:
        for email in emails:
            response = openai.responses.create(input=render(email))
            result = parse(response.output_text)
            meter.add(response.usage, model=response.model)

            correct = result["label"] == email["expected_label"]
            urgent_missed = email["expected_label"] == "urgent" and result["label"] != "urgent"
            for_human = result["label"] == "urgent" or result["confidence"] < 0.7
            ok += correct; missed += urgent_missed; meter.humans += for_human
            if not correct:
                wrong.append(email["id"])
            note = "ok" if correct else f"WRONG (expected {email['expected_label']})"
            low = " (low confidence)" if result["confidence"] < 0.7 else ""
            print(f"  {email['id']:02}  {result['label']:<17} {result['confidence']:.2f}  {note}"
                  + (f"  -> human{low}" if for_human else ""))
            rows.append({"id": email["id"], **result, "expected": email["expected_label"],
                         "for_human": for_human})

        save_json("out/triage_portal.json", rows)
        print(meter.line(len(emails)))
    print(f"correct {ok}/{len(emails)} · urgent missed {missed} · wrong {len(wrong)}"
          + (f" ({', '.join(f'#{n}' for n in wrong)})" if wrong else ""))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=40)
    main(p.parse_args().limit)
