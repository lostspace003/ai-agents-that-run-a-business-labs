# AI Agents That Run a Business: labs

The hands-on lab for the AI Agents That Run a Business video series: Microsoft Foundry and Claude, in a small accounting firm.

- **Videos:** [playlist on YouTube](https://www.youtube.com/playlist?list=PLD4zsYk02lZk)
- **Full course on Udemy:** [AI agents that run a business](https://www.udemy.com/course/ai-agents-that-run-a-business-microsoft-foundry-claude/)
- **Gennoor Learning Studio:** [gennoor.com/studio/agent-ops](https://www.gennoor.com/studio/agent-ops)

## Start here

1. Select **Code**, then **Download ZIP**, and unpack it. The folder `harbor-agents` here is the `harbor-agents.zip` that the guide mentions.
2. Follow the [lab guide](module-1/Module%201%20-%20Lab%20guide.pdf).

## The lab

| Lab | You build | Files |
|---|---|---|
| 1 | The room the agents work in: a Foundry project, a model, tracing, VS Code, and Harbor Accounting's inbox, invoices and overdue list | [Lab guide](module-1/Module%201%20-%20Lab%20guide.pdf), [harbor-agents](harbor-agents) |

## Good to know

- `harbor-agents` holds what lab 1 uses: `data/` and `common/`. The guide also lists `agents/`, `mcp/`, `evals/` and others; they come with the full course.
- Copy `.env.example` to `.env` and put your own values there. `.env` is never uploaded: `.gitignore` keeps it out.
- Azure resources cost money while they exist. Delete the resource group when you finish.
- Harbor Accounting, its clients and its suppliers are invented. Three invoices are wrong on purpose.

© Gennoor Tech. Use these files for your own learning. Please do not resell or republish them.
