"""Portal agent (2.3) against code agent, local (3.2) and hosted (3.3).

python -m agents.triage.compare
"""
import json
from common.costmeter import RUNS
from common.data import ROOT, load_emails

RUN_NAMES = {"portal": "triage_portal", "local": "triage-local", "hosted": "triage-hosted"}


def load(name: str) -> dict[int, dict]:
    path = ROOT / "out" / f"triage_{'portal' if name == 'portal' else 'code_' + name}.json"
    return {r["id"]: r for r in json.loads(path.read_text(encoding="utf-8"))}


def last_run(name: str) -> dict:
    runs = [json.loads(l) for l in RUNS.read_text(encoding="utf-8").splitlines()]
    return [r for r in runs if r["name"] == RUN_NAMES[name] and r["calls"] == 40][-1]


def table(runs: dict[str, dict[int, dict]], key: dict[int, str], stats: dict[str, dict]) -> list[str]:
    p, l, h = runs["portal"], runs["local"], runs["hosted"]
    n = len(key)
    agree = lambda a, b: sum(a[i]["label"] == b[i]["label"] for i in key)
    good = lambda r: sum(r[i]["label"] == key[i] for i in key)
    misses = sorted({i for r in runs.values() for i in key if r[i]["label"] != key[i]})
    drafts = lambda r: sum(bool(r[i]["draft"]) for i in key)
    urgent = [i for i in key if key[i] == "urgent"]
    flagged = lambda r: sum(r[i]["label"] == "urgent" for i in urgent)
    return [
        "Compare  portal (2.3)  vs  code local (3.2)  vs  code hosted (3.3)",
        f"labels agree        {agree(p, l)} / {n}          {agree(p, h)} / {n}",
        f"against the key     {good(p)} / {n}          {good(l)} / {n}          {good(h)} / {n}"
        + (f"   (misses: {', '.join(f'#{i}' for i in misses)})" if misses else ""),
        f"drafts written      {drafts(p)}               {drafts(l)}               {drafts(h)}",
        f"urgent flagged      {flagged(p)} / {len(urgent)}            {flagged(l)} / {len(urgent)}            {flagged(h)} / {len(urgent)}",
        "time                " + "".join(f"{stats[k]['seconds']:.0f} s".ljust(17) for k in runs),
        "cost                " + "".join(f"${stats[k]['cost']:.2f}".ljust(17) for k in runs),
        "same labels, now in git and in a container",
    ]


if __name__ == "__main__":
    key = {e["id"]: e["expected_label"] for e in load_emails()[:40]}
    runs = {k: load(k) for k in ("portal", "local", "hosted")}
    print("\n".join(table(runs, key, {k: last_run(k) for k in runs})))
