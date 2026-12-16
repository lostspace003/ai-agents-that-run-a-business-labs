# harbor-agents

The code for **AI Agents That Run a Business: Microsoft Foundry + Claude**. Four agents run the back office of
Harbor Accounting, a six-person bookkeeping firm: Triage, Invoice, Collections and Monday Report.
Agents draft, humans send.

## Setup in 5 steps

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

## What is where

| Folder | What |
|---|---|
| `data/` | Harbor: `make_dataset.py` (seed 2026), emails, clients, suppliers, invoice PDFs, `Overdue.xlsx`, inbox counts |
| `common/` | `settings.py` (.env), `costmeter.py` (tokens -> dollars, the line every run ends with), `tracing.py` (Application Insights), `store.py` (records for the MCP tools) |

This is the starting point for lab 1. The agents, the tool server and the evaluations belong to the later modules of the full course.

## Notes

- Every date is relative to "this Monday", 2026-11-02, so your numbers match the videos.
- `common/prices.json` holds the model prices the cost meter uses, with the date they were last checked. Check the
  Foundry price list and update it before you trust a dollar figure.
- If `az` is signed in to several tenants, set `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` in `.env`; the code then
  asks `az` for the account that owns that subscription (`common.settings.credential()`).
