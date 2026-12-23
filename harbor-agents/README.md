# harbor-agents

The code for **AI Agents That Run a Business: Microsoft Foundry + Claude**. Four agents run the back office of
Harbor Accounting, a six-person bookkeeping firm: Triage, Invoice, Collections and Monday Report.
Agents draft, humans send.

## Setup in 6 steps

1. **Python 3.13 and a virtual environment** (from this folder):
   ```
   py -3.13 -m venv .venv          # macOS/Linux: python3.13 -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Sign in to Azure** with the account that owns your Foundry project: `az login`.
3. **The env file**: `copy .env.example .env` (macOS/Linux: `cp`), then paste your project endpoint into
   `FOUNDRY_PROJECT_ENDPOINT`, your OpenAI v1 base into `FOUNDRY_OPENAI_BASE`, and keep `FOUNDRY_MODEL=gpt-5.4-mini`.
   `.env` is in `.gitignore`; only `.env.example` goes to git.
4. **The Harbor dataset**: `python -m data.make_dataset`
   ```
   emails.json: 40 emails
   invoices/: 25 PDFs, 5 suppliers
   clients.json: 8 clients, 24 invoices, 18 overdue
   inbox_stats.json: 7 days
   ```
5. **Check the connection**: `python -m common.settings --check`
   ```
   endpoint ok · model gpt-5.4-mini · credential ok (az login) · app insights connected
   ```
6. **The tool server** (from lab 4): `python -m mcp.server` in one terminal, `python -m mcp.check` in another
   (`Tools found: 6` ... `overdue -> 18 invoices, $18,550`).

## What is where

| Folder | What |
|---|---|
| `data/` | Harbor: `make_dataset.py` (seed 2026), emails, clients, suppliers, invoice PDFs, `Overdue.xlsx`, inbox counts |
| `common/` | `settings.py` (.env), `costmeter.py` (tokens -> dollars, the line every run ends with), `tracing.py` (Application Insights), `store.py` (records for the MCP tools) |
| `agents/triage/` | labs 2 and 3: the prompt, the portal run, the agent as code, the hosted deployment and the comparison |
| `mcp/` | lab 4: the Harbor MCP server (`server.py`, six tools), `check.py`, the toolbox, `ask.py`, `deploy.md` |
| `agents/invoice/` | lab 5: PDF to JSON, Harbor's checks, the approval rows and Priya's queue |

This is the code for labs 1 to 5. The other agents and the later modules belong to the full course.

## Notes

- The folder `mcp/` has the same name as the MCP Python SDK. `mcp/__init__.py` loads the SDK under that name, so
  `from mcp import ClientSession` and `python -m mcp.server` both work. Run the server with `python -m mcp.server`.
- Every date is relative to "this Monday", 2026-11-02, so your numbers match the videos.
- `common/prices.json` holds the model prices the cost meter uses, with the date they were last checked. Check the
  Foundry price list and update it before you trust a dollar figure.
- If `az` is signed in to several tenants, set `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` in `.env`; the code then
  asks `az` for the account that owns that subscription (`common.settings.credential()`).
