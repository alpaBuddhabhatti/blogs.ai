# Part 9 · A refund review is not a refund

A fictional shop uses a five-calendar-day threshold. This is a teaching example, not a real refund policy. No customer messages, tickets or payments are sent. The order records and policy are in [main.py](main.py). The demo uses an inline policy and local Python orchestration, without a search index or a hosted workflow.

## Start offline

1. From [the series repository](https://github.com/alpaBuddhabhatti/blogs.ai), choose Code → Download ZIP. Extract it and open foundry-refunds-part9 in VS Code.
2. Install Python 3.13. For Windows setup, see [the illustrated setup links and commands in Part 7](../foundry-multi-agent-part7/README.md). Use this Part 9 folder for all commands.
3. Open Terminal → New Terminal in PowerShell. Run one line at a time.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python main.py
python -m unittest -v
~~~

If activation is blocked, replace python with .\.venv\Scripts\python.exe. No Azure account or pip packages are needed for the offline checks. Compare the six expected and actual routes with [cases.txt](cases.txt). Five test methods should pass. These test Python routing and message selection, not the quality of a model's prose.

| Case | Tracking | Days past promise | Expected | Observed offline |
|---|---|---:|---|---|
| A | In transit | 4 | WAIT | WAIT |
| B | In transit | 5 | REVIEW | REVIEW |
| C | In transit | 6 | REVIEW | REVIEW |
| D | Delivered but missing | 5 | INVESTIGATE | INVESTIGATE |
| E | Refunded | 5 | CHECK_REFUND | CHECK_REFUND |
| F | Unknown order | — | VERIFY_ORDER | VERIFY_ORDER |

## Run the agents

Use an Azure subscription, a Foundry project with an accessible chat deployment and Azure CLI. [Create a project and find both settings](../foundry-multi-agent-part7/README.md#3-connect-to-foundry). Each case calls three agents. Live runs send fictional data to your model and may incur charges.

~~~powershell
python -m pip install -r requirements.txt
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Set FOUNDRY_PROJECT_ENDPOINT to the project URL ending in /api/projects/your-project and FOUNDRY_MODEL to the deployment name. Save locally. Never upload .env. If sign-in fails, confirm your Azure tenant and project permissions.

~~~powershell
python before.py --live A B D
python main.py --live A B D
~~~

OrderAgent summarises a fixture. PolicyAgent identifies the matching rule. ResponseAgent drafts a reply. Python uses the original record for the route. The first version prints the raw draft. The revised version keeps it internal and displays a fixed preview for each route. No agent can execute a refund. You can run a single case with python main.py --live B.

## Compare the runs

Read [before.txt](before.txt) and [after.txt](after.txt). On B, the first draft promised a review. The revised preview tells the customer how to request one. On D, the internal draft still promised an investigation. Only the fixed preview is intended for the customer. Wording varies across model calls. These are captured runs, not guarantees.

Try changing the threshold in a copy of the code. Check that the boundary test fails before updating expectations. Keep policy wording and code in sync. For production, use authenticated order data and an actual approval record before reporting an action.
