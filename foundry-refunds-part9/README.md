# Part 9 · A refund review is not a refund

A fictional shop uses a five-calendar-day threshold. This is a teaching example, not a real refund policy. No customer messages, tickets or payments are sent. Open [main.py](main.py) for the sample records. This standalone folder includes copies of the [Part 8](../foundry-file-search-part8/) files [delivery.txt](delivery.txt), [refunds.txt](refunds.txt) and [policy_search.py](policy_search.py). Python runs locally and uses Foundry File Search in live mode.

![Three roles and the customer preview](part9-workflow.png)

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

If activation is blocked, replace python with .\.venv\Scripts\python.exe. No Azure account or pip packages are needed for the offline checks. Compare the six expected and actual routes with [cases.txt](cases.txt). Eight test methods should pass. These test Python routing and message selection, not the quality of a model's prose.

| Case | Tracking | Days past promise | Expected | Observed offline |
|---|---|---:|---|---|
| A | In transit | 4 | WAIT | WAIT |
| B | In transit | 5 | REVIEW | REVIEW |
| C | In transit | 6 | REVIEW | REVIEW |
| D | Delivered but missing | 5 | INVESTIGATE | INVESTIGATE |
| E | Refunded | 5 | CHECK_REFUND | CHECK_REFUND |
| F | Unknown order | — | VERIFY_ORDER | VERIFY_ORDER |

## Run the agents

Use an Azure subscription, a Foundry project with a chat deployment supporting the Responses API, JSON output and File Search and Azure CLI. [Create a project and find both settings](../foundry-multi-agent-part7/README.md#3-connect-to-foundry). Each case uses three agent roles. The revised run needs permission to create files and vector stores. It uploads two fictional documents and attempts to remove both copies and the temporary store on exit. Check for leftovers after interruptions. Live runs send fictional data to your model and may incur charges.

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

The baseline in [before.py](before.py) uses an inline policy. It prints the model draft so you can inspect what it promises. The current version in [main.py](main.py) works as follows.

1. OrderAgent summarises the record. The original record goes directly to the policy lookup so an inaccurate summary cannot change that search.
2. The Part 8 policy agent retrieves a clause through File Search. Python checks the quote, source and rule ID. It reads the day threshold from R1 and R2 and checks that they agree. A missing or conflicting rule stops the demo.
3. ResponseAgent drafts an internal reply from the record, summary, clause and route. The customer preview uses predefined text for the verified route. Nothing is sent.

## Compare the runs

Read [before.txt](before.txt) and [after.txt](after.txt). These are examples from separate live runs. Model wording can change. Compare the original draft with the customer preview for B. Only a human can approve a refund under this fictional policy.

![Selected output from the two live runs](part9-comparison.jpg)

Try **python main.py --live B** for a single case. If you see a disagreement, inspect the order, rule and source file. Never bypass a failed check. The simple threshold parser assumes the sample wording and is for this exercise only. In production, maintain reviewed structured rules, verify customer identity and require a recorded approval before taking action.
