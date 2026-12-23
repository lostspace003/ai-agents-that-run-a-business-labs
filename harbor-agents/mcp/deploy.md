# Deploy the Harbor MCP server to Azure Container Apps

Module 4 runs the server locally first (`python -m mcp.server`, then `python -m mcp.check`). These steps put the
same server on Azure Container Apps so Foundry, VS Code and Claude Code can all reach it.

Names used below: resource group `rg-agentops`, region `eastus2`, registry `<registry>` (yours, unique in Azure), environment
`cae-harbor`, app `harbor-mcp`. Always pass `--subscription` to `az`; never change your default `az` account.

## 1. What goes in the image

`mcp/Dockerfile` (build context = repo root, so `common/` and `data/` are copied in):

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY mcp/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common/ common/
COPY data/ data/
COPY mcp/ mcp/
ENV HOST=0.0.0.0 PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python", "-m", "mcp.server"]
```

- `HOST=0.0.0.0` turns off FastMCP's localhost-only Host check, which would otherwise answer 421 to the
  Container Apps host name. The `X-Harbor-Key` check in `server.py` still protects `/mcp`.
- Start with `python -m mcp.server`, not `uvicorn mcp.server:app`: the folder `mcp/` shares its name with the
  MCP SDK, and `mcp/__init__.py` routes `-m mcp.server` to our file (`mcp.server` as an import name is the SDK).

## 2. Provision and deploy with azd

`mcp/azure.yaml`:

```yaml
name: harbor-mcp
services:
  harbor-mcp:
    project: ..
    docker:
      path: mcp/Dockerfile
      context: ..
    host: containerapp
```

Then, from `mcp/`:

```
azd auth login --tenant-id <tenant of the subscription>
azd env new harbor --subscription <subscription id> --location eastus2
azd up
```

Expected last lines:

```
  (✓) Done: Container App: harbor-mcp
  - Endpoint: https://harbor-mcp.<env>.eastus2.azurecontainerapps.io/

SUCCESS: Your up workflow to provision and deploy to Azure completed in 4 minutes 12 seconds.
```

`azd up` needs an `infra/` folder (Bicep for a Container Apps environment, the container app with external ingress on
port 8000, and a Log Analytics workspace). Start from the Learn tutorial "Build and deploy a Python MCP server to Azure
Container Apps" (`azd init` with its template) and keep only the container app.

## 2b. The route used for the course (az only, no Docker on the laptop)

The registry builds the image in the cloud (`az acr build`), so the laptop needs no Docker. `.dockerignore` at the repo
root keeps `.env`, `.venv`, `out/` and `data/out/` out of the image.

```
az acr create -n <registry> -g rg-agentops --subscription <sub> -l eastus2 --sku Basic
az acr build -r <registry> --subscription <sub> -t harbor-mcp:v1 -f mcp/Dockerfile .
az containerapp env create -n cae-harbor -g rg-agentops --subscription <sub> -l eastus2
az containerapp create -n harbor-mcp -g rg-agentops --subscription <sub> --environment cae-harbor   --image <registry>.azurecr.io/harbor-mcp:v1 --registry-server <registry>.azurecr.io --registry-identity system   --ingress external --target-port 8000 --min-replicas 0 --max-replicas 1   --secrets harbor-mcp-key=<HARBOR_MCP_KEY from .env> --env-vars HARBOR_MCP_KEY=secretref:harbor-mcp-key
```
If `create` stops at the AcrPull role (new identity not yet in the directory): assign AcrPull with
`--assignee-object-id <principalId> --assignee-principal-type ServicePrincipal`, then `az containerapp registry set ... --identity system`
and `az containerapp update ... --image ...` with the secret and env var.

Approval rows written through the Azure server land in the container's `data/out/approvals.jsonl` (lost when it scales
to zero); local runs write the repo's `data/out/approvals.jsonl`.

## 3. The key as a Container Apps secret

```
az containerapp secret set -n harbor-mcp -g rg-agentops --subscription <sub> --secrets harbor-mcp-key=<HARBOR_MCP_KEY from .env>
az containerapp update -n harbor-mcp -g rg-agentops --subscription <sub> --set-env-vars HARBOR_MCP_KEY=secretref:harbor-mcp-key
```

Never put the key in the image, in `azure.yaml` or in git.

## 4. Check it

```
curl https://harbor-mcp.<env>.eastus2.azurecontainerapps.io/health          # {"status":"ok","tools":6}
python -m mcp.check --url https://harbor-mcp.<env>.eastus2.azurecontainerapps.io/mcp
```

The second command prints the six tools and `overdue -> 18 invoices, $18,550`. Without the right key it prints
`401 missing or wrong X-Harbor-Key`.

## 5. Register it with Foundry (module 4.3)

```
azd ext install microsoft.foundry
azd ai project set https://<resource>.services.ai.azure.com/api/projects/harbor
azd ai connection create harbor-mcp-conn --kind remote-tool --target https://harbor-mcp.<env>.eastus2.azurecontainerapps.io/mcp --auth-type custom-keys --custom-key "X-Harbor-Key=<key>"
python -m mcp.register_toolbox
azd ai connection create harbor-tools-conn --kind remote-tool --target "https://<resource>.services.ai.azure.com/api/projects/harbor/toolboxes/harbor-tools/mcp?api-version=v1" --auth-type user-entra-token --audience https://ai.azure.com
```

Approval: the toolbox stays `require_approval="never"` (a toolbox can only say always or never for the whole server).
Through a toolbox the tools are named `harbor___<tool>` (three underscores). The agent's MCP tool (`mcp/ask.py`) sets
`require_approval={"always": {"tool_names": ["harbor___write_approval"]}, "never": {"tool_names": [the five read tools]}}`;
without the `never` list every tool asks for approval. If `azd` is signed in to another tenant, create the
connections with `az rest` instead: lab 4 shows both routes.

## 6. Cost and clean-up

One Container App with scale-to-zero costs little while idle. Delete it with `azd down` (from `mcp/`), or `az containerapp delete`,
when you no longer need it.
