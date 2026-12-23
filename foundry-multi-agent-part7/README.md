# Part 7 · Three agents, two MCP tools

Investigate a sales decline across ten fictional stores. The Sales Analyst reads sales, the Inventory Analyst checks stock, and the Business Advisor receives both reports without tools. The Python workflow runs locally. Only the live runs send the question and sample results to your Foundry model.

![Workflow and tool assignments](part7-workflow.png)

## New to Microsoft Foundry?

**Start offline.** Sections 1 and 2 run on your computer with sample data. You can check both reports without an Azure account. Section 3 runs the three agents with a deployed model and can incur charges.

For a guided tour, see [Part 1 — Build your first agent in the portal](https://medium.com/@meetalpa/part-1-microsoft-foundry-for-beginners-build-your-first-agent-in-the-portal-aea8fabd8aee) and [Part 2 — Work with agents in VS Code](https://medium.com/@meetalpa/part-2-microsoft-foundry-for-beginners-build-and-manage-agents-from-vs-code-5b26fe460c0b). You can skip the earlier projects and the Foundry Toolkit for this example.

## 1. Set up VS Code on Windows

1. Install the [Python install manager](https://www.python.org/downloads/windows/). In a new PowerShell window, run `py install 3.13`. If Python 3.13 is already installed, just verify it with `py -3.13 --version`.
2. Install [VS Code](https://code.visualstudio.com/download). Open Extensions with Ctrl+Shift+X, search for **Python** and install the extension published by Microsoft.
3. Open the [series repository](https://github.com/alpaBuddhabhatti/blogs.ai). Choose **Code → Download ZIP** and extract it. In VS Code, choose **File → Open Folder** and select `blogs.ai-main/foundry-multi-agent-part7` inside the extracted files. You should see `main.py` and `requirements.txt` in Explorer.
4. Choose **Terminal → New Terminal** and use PowerShell. Run the commands below one at a time. The first creates an isolated Python environment. The second activates it. Check that the printed path ends in `.venv\Scripts\python.exe` before installing packages.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
~~~

Select **Python: Select Interpreter** from Ctrl+Shift+P and choose the local .venv. If PowerShell blocks activation, replace python with .\.venv\Scripts\python.exe in each command. On macOS or Linux, use python3.13 -m venv .venv followed by source .venv/bin/activate.

## 2. Start offline

~~~powershell
python retail.py
python main.py --offline
python main.py --offline --variant
python -m unittest -v
~~~

The first command creates or resets the two local lab databases. Keep personal data separate. The reports use the same server as the agents. Offline mode checks the tools without invoking a model. The two tests check tool assignments, totals and store-level stockouts.

| Check | retail.sqlite | variant.sqlite |
|---|---:|---:|
| August revenue | £100,000 | £100,000 |
| September revenue | £82,000 | £88,000 |
| Tablet change | −£12,000 | −£12,000 |
| Headphone change | −£6,000 | £0 |
| Total change | −18% | −12% |

Only the September headphone quantity changes, from 44 to 50 units per store at £100 each. Both datasets have 18 days of zero tablet stock at each of stores 1–4. ALL is the total. Exclude it when summing individual rows.

## 3. Connect to Foundry

Already have a working Part 6 deployment? Reuse its endpoint and deployment name and skip to **Sign in from VS Code**.

### Create a project and deploy a model

1. Sign in to [Microsoft Foundry](https://ai.azure.com/) using an account with an active Azure subscription. If your organisation manages Azure, ask the administrator for an existing project and permission to invoke its model, or permission to create a project and deploy a model.
2. Open the project selector at the top left and choose **Create new project**. Enter a name such as `retail-demo`. Review the subscription, resource group and region under the advanced options, then choose **Create project**.
3. Open **Build → Catalog → Model Catalog**. Choose a chat model that supports tool calling, such as `gpt-5-mini` if available. Review pricing and quota, then select **Deploy → Default settings**. Wait for deployment to finish. Copy the **deployment name** exactly, including any custom name.
4. Return to the project welcome screen and copy the **project endpoint**. It should include `/api/projects/` followed by your project name. A model inference URL will not work here.

See [Microsoft’s illustrated setup guide](https://learn.microsoft.com/en-us/azure/foundry/tutorials/quickstart-create-foundry-resources) for the portal screens.

### Sign in from VS Code

Install the [Azure CLI for Windows](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-windows) using the MSI installer. Restart VS Code, reopen the Part 7 folder, open a new PowerShell terminal and reactivate the environment with `.\.venv\Scripts\Activate.ps1`. Run `az version` to check the installation. When the browser opens after `az login`, use the account and subscription you used for Foundry.

~~~powershell
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Replace the two blank values in `.env` with your own details. These are examples only.

~~~dotenv
FOUNDRY_PROJECT_ENDPOINT=https://my-resource.services.ai.azure.com/api/projects/retail-demo
FOUNDRY_MODEL=gpt-5-mini
~~~

Save with Ctrl+S. Keep `.env` local. This example uses your Azure CLI sign-in, so you do not need an API key. Run these commands separately and check for SalesAnalyst, InventoryAnalyst and BusinessAdvisor in each response.

~~~powershell
python main.py
python main.py --variant
~~~

Read the three reports in order. Expect different wording each time. Check the advisor against the table. In the variant there is no headphone decline to investigate. Reject any claim that the £12,000 difference measures unmet demand. Check daily orders and replenishment timing before deciding what to buy.

[Compare the four VS Code screenshots](./images) covering the offline data, tests and both live results.

## 4. Read the code

- retail.py generates both datasets from scratch.
- server.py exposes two read-only reports over standard input and output. The application launches it automatically.
- main.py assigns one function to each analyst and none to the advisor. SequentialBuilder passes earlier messages forward. Limiting tool access does not hide earlier reports.
- test_workflow.py checks both configurations over MCP. It does not evaluate model judgement.

## Troubleshooting

- Missing database — run python retail.py from the project folder.
- Missing package — verify sys.executable and reinstall requirements in that interpreter.
- Authentication failure — verify the tenant, project endpoint and model access. Sign in again if needed.
- Unexpected totals — check the dataset name and offline results. A missing report is a reason to stop and investigate.

[Part 5 project](https://github.com/alpaBuddhabhatti/blogs.ai/tree/main/foundry-multi-agent-part5) · [Part 6 project](https://github.com/alpaBuddhabhatti/blogs.ai/tree/main/foundry-mcp-part6)

