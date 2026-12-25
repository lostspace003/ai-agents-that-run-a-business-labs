# AI Agents That Run a Business: labs

The hands-on labs for the AI Agents That Run a Business video series: Microsoft Foundry and Claude, in a small accounting firm.

- **Videos:** [playlist on YouTube](https://www.youtube.com/playlist?list=PLD4zsYk02lZk)
- **Full course on Udemy:** [AI agents that run a business](https://www.udemy.com/course/ai-agents-that-run-a-business-microsoft-foundry-claude/)
- **Gennoor Learning Studio:** [gennoor.com/studio/agent-ops](https://www.gennoor.com/studio/agent-ops)

## Start here

1. Select **Code**, then **Download ZIP**, and unpack it. The folder `harbor-agents` here is the `harbor-agents.zip` that the guide mentions.
2. Follow the [lab 1 guide](module-1/Module%201%20-%20Lab%20guide.pdf), then go on in order: each lab builds on the one before.

## The labs

| Lab | You build | Files |
|---|---|---|
| 1 | The room the agents work in: a Foundry project, a model, tracing, VS Code, and Harbor Accounting's inbox, invoices and overdue list | [Lab guide](module-1/Module%201%20-%20Lab%20guide.pdf), [harbor-agents](harbor-agents) |
| 2 | The Triage agent in the Foundry portal: it labels 40 emails, drafts replies and shows its time and cost | [Lab guide](module-2/Module%202%20-%20Lab%20guide.pdf), [agents/triage](harbor-agents/agents/triage) |
| 3 | The same agent as code: Agent Framework, a local server, and a hosted agent deployed from source | [Lab guide](module-3/Module%203%20-%20Lab%20guide.pdf), [agents/triage](harbor-agents/agents/triage) |
| 4 | Tools via MCP: one server with six tools, on Azure Container Apps, used from Foundry, GitHub Copilot and Claude Code | [Lab guide](module-4/Module%204%20-%20Lab%20guide.pdf), [mcp](harbor-agents/mcp) |
| 5 | The Invoice agent: 25 supplier PDFs read, checked, and approved, held or sent to Priya | [Lab guide](module-5/Module%205%20-%20Lab%20guide.pdf), [agents/invoice](harbor-agents/agents/invoice) |

## Which video goes with which lab

The module video shows every lesson of the lab in order. [Modules 0 to 5 in one video](https://youtu.be/2SdSFNoCZVs).

| Lab | Module video |
|---|---|
| 1 | [Module 1](https://youtu.be/6vZM6da12xA) |
| 2 | [Module 2](https://youtu.be/E2z3gBhSJBg) |
| 3 | [Module 3](https://youtu.be/IisZaJBgRGE) |
| 4 | [Module 4](https://youtu.be/LnT19l6iXP0) |
| 5 | [Module 5](https://youtu.be/nyE1WfjgVWw) |

## Good to know

- `harbor-agents` holds what labs 1 to 5 use: `data/`, `common/`, `agents/triage`, `agents/invoice` and `mcp/`. The guides also mention `evals/`, `CODE-SPEC.md` and later modules; they come with the full course.
- Where a guide says "create" a file, the finished file is already here: read it, or write your own and compare. Line numbers can differ by a few lines.
- Lab 5, step 17: to answer as Priya, run `python -m agents.invoice.queue --for priya`.
- Copy `.env.example` to `.env` and put your own values there. `.env` is never uploaded: `.gitignore` keeps it out.
- Azure resources cost money while they exist. Delete the resource group when you finish.
- Harbor Accounting, its clients and its suppliers are invented. Three invoices are wrong on purpose.

© Gennoor Tech. Use these files for your own learning. Please do not resell or republish them.
