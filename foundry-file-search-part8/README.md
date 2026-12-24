# Part 8 · Can I request a refund review?

Find the source of a support answer with Microsoft Foundry File Search. This is a fictional policy, not a statement of consumer rights. No order system, payment or ticketing tools are connected.

![Question, retrieval and quote validation](part8-workflow.png)

## 1. Try it without Azure

Install [Python 3.13](https://www.python.org/downloads/windows/) and [VS Code](https://code.visualstudio.com/download) with the Microsoft Python extension. In the [repository](https://github.com/alpaBuddhabhatti/blogs.ai), choose Code → Download ZIP and extract it. In VS Code choose File → Open Folder → foundry-file-search-part8. Open Terminal → New Terminal and choose PowerShell. No earlier project is required.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python main.py
python -m unittest -v
~~~

If activation is blocked, use .\.venv\Scripts\python.exe in place of python. Use Ctrl+Shift+P → Python: Select Interpreter and select .venv. On macOS/Linux, use python3.13 -m venv .venv and source .venv/bin/activate.

The first run prints [delivery.txt](delivery.txt) and [refunds.txt](refunds.txt). The five [local tests](test_policy.py) use simulated search hits. Check [tests.txt](tests.txt) for the expected output. These tests do not call a model.

![VS Code showing five passing validation tests](part8-tests.jpg)

## 2. Run File Search

Use a Foundry project and a chat deployment supporting Responses, File Search and JSON output. You need permission to upload files, manage vector stores and call the model. Follow [the Part 7 setup](../foundry-multi-agent-part7/README.md#3-connect-to-foundry) or [Microsoft’s project guide](https://learn.microsoft.com/en-us/azure/foundry/tutorials/quickstart-create-foundry-resources). Copy the endpoint from the project welcome screen and the deployment name from your deployment. Install [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-windows), restart VS Code and reactivate .venv if needed.

~~~powershell
python -m pip install -r requirements.txt
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Save your own values in .env. Example only:

~~~dotenv
FOUNDRY_PROJECT_ENDPOINT=https://my-resource.services.ai.azure.com/api/projects/my-project
FOUNDRY_MODEL=my-chat-deployment
~~~

Keep .env private. Run **python main.py --live**. This sends the two sample files and four questions to Foundry. Model and storage charges may apply.

| Question | Expected | Observed | Source |
|---|---|---|---|
| In transit, day 4 | Wait | R2 | refunds.txt |
| In transit, day 5 | Request review | R1 | refunds.txt |
| Marked delivered, reported missing | Investigate | D1 | delivery.txt |
| Missed birthday compensation | Unsupported | UNKNOWN | No matching clause |

![VS Code showing all four live answers](part8-live.jpg)

See [captured output](results.txt). Each live run creates a temporary vector store, waits for indexing and requests search results through the Responses API. [policy_search.py](policy_search.py) checks the quote against both the returned passage and the named local file. Matching text alone cannot prove that the agent chose the right clause. The example checks the returned ID separately. UNKNOWN means the agent found no applicable rule. An empty search response raises an error.

## 3. Troubleshoot and clean up

- For sign-in or permission errors, check the Azure account, tenant and project permissions. For a missing deployment, check the deployment name and endpoint.
- For a quote mismatch, compare the file and returned passage. Keep each rule on one line. A changed threshold should trigger a check, not a guess.
- Normal exit and Python exceptions trigger deletion of the temporary store and uploaded copies. After an interruption or cleanup error, inspect the project and remove only this run’s leftover refund-lab store and copies. Never upload real customer records for this exercise.
- Read [Microsoft’s File Search guide](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/file-search). Continue to [Part 9](../foundry-refunds-part9/) to add order records and customer replies.
