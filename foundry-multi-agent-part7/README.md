# Part 7 · Three agents, two MCP tools

Investigate a sales decline across ten fictional stores. The Sales Analyst reads sales, the Inventory Analyst checks stock, and the Business Advisor receives both reports without tools. The Python workflow runs locally. Only the live runs send the question and sample results to your Foundry model.

![Workflow and tool assignments](part7-workflow.png)

## 1. Open the project

Download the project ZIP and extract it, or clone the [series repository](https://github.com/alpaBuddhabhatti/blogs.ai). Open the folder containing this README and main.py in VS Code. No previous project is required. Use Python 3.13 and PowerShell. In a terminal already in this folder, skip Set-Location. It changes folders, while activation selects Python.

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

Use a Foundry project with a deployed chat model that supports tool calling, permission to invoke it and the Azure CLI. Live runs can incur model charges. Reuse your Part 6 endpoint and deployment name if available.

~~~powershell
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Set FOUNDRY_PROJECT_ENDPOINT to the project endpoint and FOUNDRY_MODEL to the model deployment name. Save the file. Never commit .env.

~~~powershell
python main.py
python main.py --variant
~~~

Read the three reports in order. Expect different wording each time. Check the advisor against the table. In the variant there is no headphone decline to investigate. Reject any claim that the £12,000 difference measures unmet demand. Check daily orders and replenishment timing before deciding what to buy.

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
