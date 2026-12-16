"""Cost meter: tokens times price, and the one line every run ends with.

python -m common.costmeter --last                      # the last local run
python -m common.costmeter --hours 168 [--agent triage]  # from Application Insights
"""
import argparse, atexit, json, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data" / "out" / "runs.jsonl"
UNITS = {"triage": "emails", "invoice": "invoices", "collections": "overdue", "report": "reports", "ops": "questions"}
WHO = {"collections": "Priya"}

# Price per 1M input / output tokens, in common/prices.json.
# Update from the Foundry price list; last checked 2026-11-01 (the date is in the file too).
PRICES = json.loads((ROOT / "common" / "prices.json").read_text(encoding="utf-8"))["per_1m_tokens"]


def cost_of(model: str, in_tokens: int, out_tokens: int) -> float:
    p = PRICES[max((k for k in PRICES if model.startswith(k)), key=len)]    # gpt-5.4-mini-2026-03-17 -> gpt-5.4-mini
    return in_tokens * p["in"] / 1_000_000 + out_tokens * p["out"] / 1_000_000


class CostMeter:
    """with CostMeter("triage") as meter: ... meter.add(response) ... print(meter.line(40, 3))"""

    def __init__(self, name: str, unit: str | None = None, model: str | None = None):
        agent = name.replace("_", "-").split("-")[0]
        self.name, self.model = name, model
        self.unit, self.who = unit or UNITS.get(agent, "tasks"), WHO.get(agent, "a human")
        self.calls = self.in_tokens = self.out_tokens = self.items = self.humans = 0
        self.dollars, self.start, self.end, self.shown = 0.0, time.perf_counter(), None, False
        self.last_line, self.runs = None, RUNS

    def add(self, usage, model: str | None = None) -> None:
        """usage = response.usage (or the whole response, or Agent Framework usage_details)."""
        model = model or getattr(usage, "model", None) or self.model or _default_model()
        usage = getattr(usage, "usage", None) or usage
        i, o = _tokens(usage)
        self.calls += 1; self.in_tokens += i; self.out_tokens += o
        self.dollars += cost_of(model, i, o)

    def cost(self) -> float:
        return self.dollars

    @property
    def seconds(self) -> float:
        return (self.end or time.perf_counter()) - self.start

    def line(self, n: int | None = None, for_human: int | None = None) -> str:
        self.shown = True
        n = (self.items or self.calls) if n is None else n
        human = self.humans if for_human is None else for_human
        unit = self.unit[:-1] if n == 1 and self.unit.endswith("s") else self.unit
        self.last_line = f"{n} {unit} · {self.seconds:.0f} s · ${self.cost():.2f} · {human} for {self.who}"
        return self.last_line

    def line_ops(self, calls: int, approvals: int) -> str:
        self.shown = True
        self.last_line = (f"1 question · {calls} tool call{'s' if calls != 1 else ''} · {self.seconds:.0f} s · "
                          f"${self.cost():.2f} · {approvals} approval{'s' if approvals != 1 else ''}")
        return self.last_line

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.end = time.perf_counter()
        atexit.register(self.save)        # at the end: print the line if the script did not, then log the run

    def save(self) -> None:
        printed = self.shown
        text = self.last_line if printed else self.line()
        if not printed:
            print(text)
        self.runs.parent.mkdir(parents=True, exist_ok=True)
        rec = {"name": self.name, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "calls": self.calls, "in_tokens": self.in_tokens, "out_tokens": self.out_tokens,
               "cost": round(self.dollars, 6), "seconds": round(self.seconds, 1), "line": text}
        with self.runs.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")


def _tokens(usage) -> tuple[int, int]:
    def get(*names):
        for n in names:
            v = usage.get(n) if isinstance(usage, dict) else getattr(usage, n, None)
            if v is not None:
                return int(v)
        return 0
    return (get("input_tokens", "input_token_count", "prompt_tokens"),
            get("output_tokens", "output_token_count", "completion_tokens"))


def _default_model() -> str:
    from common.settings import settings
    return settings.FOUNDRY_MODEL


# Module-level helpers for runners that prefer functions: costmeter.task(...) then costmeter.line(...)
_current: CostMeter | None = None


def task(name: str, **kw) -> CostMeter:
    global _current
    _current = CostMeter(name, **kw)
    return _current


def line(tasks: int, unit: str | None = None, humans: int = 0) -> str:
    if unit:
        _current.unit = unit if tasks == 1 or unit.endswith("s") else unit + "s"
    return _current.line(tasks, humans)


# ---------------------------------------------------------------- reading the traces (module 8)
KQL = """
let ops = dependencies
| where timestamp > ago({hours}h)
| extend agent = tostring(customDimensions["gen_ai.agent.name"])
| where isnotempty(agent){agent_filter}
| distinct operation_Id, agent;
let chats = dependencies
| where timestamp > ago({hours}h)
| where tostring(customDimensions["gen_ai.operation.name"]) == "chat"
| extend model = replace_regex(tostring(customDimensions["gen_ai.request.model"]), @"-\\d{{4}}-\\d{{2}}-\\d{{2}}$", "")
| where isnotempty(model);
// hosted agents log each model call twice (the agent's span and the platform's "responsesapi" span): count it once
let platform = chats | where cloud_RoleName == "responsesapi" | distinct operation_Id;
chats
| where cloud_RoleName == "responsesapi" or operation_Id !in (platform)
| join kind=inner ops on operation_Id
| summarize tasks = dcount(operation_Id),
            in_tokens = sum(toint(customDimensions["gen_ai.usage.input_tokens"])),
            out_tokens = sum(toint(customDimensions["gen_ai.usage.output_tokens"]))
    by agent, model
| order by agent asc
"""


def from_traces(hours: int, agent: str | None = None) -> list[tuple]:
    from azure.monitor.query import LogsQueryClient
    from common.settings import settings, credential
    query = KQL.format(hours=hours, agent_filter=f'\n| where agent == "{agent}"' if agent else "")
    res = LogsQueryClient(credential()).query_resource(settings.APPINSIGHTS_RESOURCE_ID, query, timespan=None)
    return [(r[0], r[1], r[2], r[3], r[4], cost_of(r[1], r[3], r[4])) for t in res.tables for r in t.rows]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--last", action="store_true", help="the last local run (data/out/runs.jsonl)")
    p.add_argument("--agent", help="only runs or traces of this agent")
    p.add_argument("--hours", type=int, help="read token usage from Application Insights")
    a = p.parse_args()
    if a.hours:
        rows = from_traces(a.hours, a.agent)
        print(f"{'agent':<20} {'tasks':>6}  {'model':<18} {'input':>10} {'output':>9} {'cost':>8} {'per task':>9}")
        for agent, model, tasks, i, o, cost in rows:
            print(f"{agent:<20} {tasks:>6}  {model:<18} {i:>10,} {o:>9,} {f'${cost:.2f}':>8} {f'${cost / max(tasks, 1):.4f}':>9}")
        label = "week total" if a.hours == 168 else f"total, last {a.hours} h,"
        print(f"{label} ${sum(r[5] for r in rows):.2f} · {sum(r[2] for r in rows)} tasks")
        return
    runs = [json.loads(l) for l in RUNS.read_text(encoding="utf-8").splitlines()] if RUNS.exists() else []
    runs = [r for r in runs if not a.agent or r["name"].replace("_", "-").startswith(a.agent)]
    if not runs:
        print("no runs yet: run an agent first"); return
    r = runs[-1]; n = max(r["calls"], 1)
    print(f"run: {r['name']} · {r['calls']} calls · in {r['in_tokens']:,} tokens · out {r['out_tokens']:,} tokens"
          f" · ${r['cost']:.2f} · avg {r['in_tokens'] / n:.0f} in / {r['out_tokens'] / n:.0f} out")
    print(r["line"])


if __name__ == "__main__":
    import common  # noqa: F401  (UTF-8 console)
    main()
