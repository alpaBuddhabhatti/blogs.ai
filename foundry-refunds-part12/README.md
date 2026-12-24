# Part 12 · End-to-end refund automation

Follow a fictional missing parcel from a customer question to a reply preview. The demo runs on your computer. It never sends a message, pays a refund or creates an external ticket.

![MCP, Foundry, human review and Power Fx](part12-workflow.png)

## 1. Start here

You do not need previous projects. Install [Python 3.13](https://www.python.org/downloads/windows/), [VS Code](https://code.visualstudio.com/download) with the Microsoft Python extension and the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0) for Power Fx. Restart VS Code. On the [repository](https://github.com/alpaBuddhabhatti/blogs.ai) choose Code → Download ZIP, extract it and open **foundry-refunds-part12** using File → Open Folder.

Open Terminal → New Terminal. Use PowerShell and run each command separately. The first build needs network access to Python packages and NuGet.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
dotnet build -c Release
python -m unittest -v
~~~

If PowerShell blocks activation use .\.venv\Scripts\python.exe instead of python. On macOS/Linux use python3.13 -m venv .venv and source .venv/bin/activate. Choose .venv in Python: Select Interpreter. Use -v without -b so MCP can start its subprocess with a real stderr stream.

Expect [15 passing tests](tests.txt). Tests use temporary databases, the local MCP server, the Power Fx interpreter and simulated model responses for error cases. They do not call Azure.

![VS Code test results](part12-tests.jpg)

## 2. Choose your run

**Local** uses the actual MCP lookup, Python policy mapping, SQLite and Power Fx. Run this for all six cases without Azure.

~~~powershell
python main.py submit B C A D E F
~~~

**Live** adds three Foundry roles. Start with a fresh folder or rename reviews.sqlite while the app is closed. Existing review rows are reused, even if you change modes. Follow [Part 8 setup](../foundry-file-search-part8/README.md#2-run-file-search) for a Foundry project, Azure CLI and a chat deployment supporting Responses, File Search and JSON output. The signed-in user needs permission to manage files and vector stores and call the model.

~~~powershell
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Set FOUNDRY_PROJECT_ENDPOINT to your project URL ending in /api/projects/your-project and FOUNDRY_MODEL to the deployment name. Save .env locally. Never commit it. Live runs upload the two fictional policies and send sample case details to your deployment. Charges may apply. The app attempts to delete its temporary refund-finale store and uploaded files on exit. Check for leftovers after interruptions.

~~~powershell
python main.py submit B C A D E F --live
~~~

For a shorter live run, use **python main.py submit B --live**. Submit C separately if testing rejection too.

![Order B from the recorded live run](part12-order.jpg)

## 3. Compare the six cases

[Orders](orders.json) contains five rows. F is absent on purpose. The same question is used every time. See the [full live transcript](live.txt) and [Order B excerpt](order-B.txt).

| Order | Facts | Expected local outcome | Recorded live run |
|---|---|---|---|
| A | 4 days late | R2, check tracking | R2 |
| B | 5 days late | R1, pending | WAIT |
| C | 6 days late | R1, pending | WAIT |
| D | Marked delivered but missing | D1, investigate | Stopped, evidence unverified |
| E | Refund recorded | R3, check previous refund | R3 |
| F | Missing order | D2, verify number | D2 |

An [earlier version returned D1](earlier-D.txt). The recorded six-case run withheld the reply for D. Its internal model summary also inferred a delivery date that the record did not establish. Do not treat the generated text as evidence. Compare the actual tracking record with [delivery.txt](delivery.txt). A failed policy check is neither a rejection nor approval.

## 4. Review and resume

Stop and restart the program between steps if you like. Use only fictional aliases and reasons. Each command asks for three inputs, one per line.

~~~powershell
python main.py status B C
python main.py review B
~~~

Enter **approve**, **Alex**, **Carrier confirmed loss.** Expect APPROVED → PAYMENT_REVIEW. No payment has been issued.

~~~powershell
python main.py review C
~~~

Enter **reject**, **Sam**, **Customer confirmed arrival.** Expect REJECTED → DECLINED. The reason stays internal.

~~~powershell
python main.py status B C
python main.py review B
~~~

The saved result should appear without a second decision prompt. The [captured decisions](decisions.txt) use scripted inputs for these two reviewers. The screenshots show saved CLI excerpts in VS Code.

![Approval and rejection previews](part12-decisions.jpg)

To inspect your local reviews.sqlite in a SQLite viewer:

~~~sql
SELECT id, status, reviewer, reason, decided_at FROM reviews ORDER BY id;
~~~

## 5. How it fits together

- [server.py](server.py) exposes a single read-only order lookup. [main.py](main.py) starts MCP automatically and calculates the expected policy category using a fixed five-day threshold.
- The Order Agent summarises the record. The Policy Agent uses [File Search](policy_search.py) to retrieve a rule for that category. Python checks the rule ID, passage and filename. Keep the threshold in sync with [refunds.txt](refunds.txt).
- The Response Agent creates an internal draft. Only standard previews are shown as customer-facing text. SQLite stores eligible orders and a conditional update accepts a decision only while pending.
- [Program.cs](Program.cs) runs [route.fx](route.fx). WAIT, PAYMENT_REVIEW and DECLINED each have a preview. CHECK_RECORD stops on an unknown status or a final decision missing a reviewer. Rebuild after editing the formula.
- If an order is already saved, submission returns that state. If evidence is missing, investigate the policy and source before resubmitting. Service or authentication failures may interrupt the batch. Use status to inspect saved progress.

This is a local teaching example. A typed alias is not authentication. Production use needs identity checks, order ownership, reviewer permissions, current order data, durable audit history and independent controls on messages and payments.
