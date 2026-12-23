"""Run the code agent on Harbor's inbox: on this laptop, or the hosted copy in Foundry.

python -m agents.triage.run_local --limit 10
python -m agents.triage.run_local --limit 40 --target hosted
"""
import argparse, asyncio
from agents.triage.agent import build_agent, render
from agents.triage.hosted import ask_hosted
from agents.triage.run_portal import parse
from common.costmeter import CostMeter
from common.data import load_emails, save_json


async def main(limit: int, target: str):
    agent = build_agent() if target == "local" else None
    emails = load_emails()[:limit]
    ok = missed = 0; wrong, rows = [], []
    with CostMeter(f"triage-{target}") as meter:
        for email in emails:
            if target == "local":
                r = await agent.run(render(email)); text, usage = r.text, r.usage_details
            else:
                text, usage = await asyncio.to_thread(ask_hosted, render(email))
            result = parse(text); meter.add(usage)
            good = result["label"] == email["expected_label"]
            ok += good
            if not good: wrong.append(email["id"])
            missed += email["expected_label"] == "urgent" and result["label"] != "urgent"
            meter.humans += result["label"] == "urgent" or result["confidence"] < 0.7
            print(f"  {email['id']:02}  {email['from_name'].split(', ')[-1][:28]:<28} {result['label']:<17} "
                  f"{result['confidence']:.2f}  {'draft ✓' if result['draft'] else '       '}  {'ok' if good else 'WRONG'}")
            rows.append({"id": email["id"], **result})
        save_json(f"out/triage_code_{target}.json", rows)
        print(meter.line(len(emails)))
    print(f"correct {ok}/{len(emails)} · urgent missed {missed} · wrong {len(wrong)}"
          + (f" ({', '.join(f'#{n}' for n in wrong)})" if wrong else ""))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--limit", type=int, default=40)
    p.add_argument("--target", choices=["local", "hosted"], default="local")
    a = p.parse_args(); asyncio.run(main(a.limit, a.target))
