# Part 10 · Human-in-the-loop refund approvals

Order B is five days late. [Part 9](../foundry-refunds-part9/) recommended a review. Here we save the request, stop the program and let a reviewer resume it later. This standalone example reuses [Part 8 File Search](../foundry-file-search-part8/) for an optional live policy check. Python and SQLite handle the pause and decision locally. No hosted workflow, payment or email is created.

![File Search checks eligibility, a reviewer decides, and the app previews a reply](part10-workflow.png)

## 1. Start in VS Code

1. Install [Python 3.13](https://www.python.org/downloads/windows/) and [VS Code](https://code.visualstudio.com/download) with the Microsoft Python extension.
2. In the [repository](https://github.com/alpaBuddhabhatti/blogs.ai), choose **Code → Download ZIP**. Extract it. Choose **File → Open Folder** and open **foundry-approvals-part10**. Check that main.py appears in Explorer.
3. Choose **Terminal → New Terminal** and use PowerShell. Run one line at a time.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m unittest -bv
python main.py submit A
~~~

If activation is blocked, use .\.venv\Scripts\python.exe instead of python. On macOS/Linux use python3.13 -m venv .venv and source .venv/bin/activate. The offline demo needs only Python. Expect **7 tests, OK** and **WAIT** for A, which is four days late. See [tests](test_review.py) and [captured output](tests.txt).

## 2. Choose offline or live before you submit B

**Offline** — go straight to section 3. The app selects the local sample rule using the fixed five-day threshold.

**Live** — use a Foundry project with a Responses deployment supporting File Search and JSON output. Follow [the Part 8 setup guide](../foundry-file-search-part8/README.md#2-run-file-search) for model access, Azure CLI and permissions. In the Part 10 terminal run:

~~~powershell
python -m pip install -r requirements.txt
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
code .env
~~~

Save FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL (your deployment name) in .env. Keep it private. Add **--live** to the two submit B commands below, exactly as in the screenshots. Each new live submission uploads [refunds.txt](refunds.txt) and [delivery.txt](delivery.txt), indexes them and checks the selected quote against the local policy. File Search and model use can incur charges. The script attempts to remove its temporary files and vector store on exit. Check for leftovers if interrupted. Never upload real customer data.

## 3. Approve in lab one

~~~powershell
python main.py submit B --lab one
python main.py status B --lab one
python main.py review B --lab one
~~~

The first command ends at PENDING. Close and reopen the terminal if you like, then reactivate your environment. At the review prompts type **approve**, **Alex**, and **Carrier confirmed parcel loss.** separately. Use fictional details only. Expect APPROVED and a preview that payment has not been issued.

![Approval transcript](part10-approve.jpg)

## 4. Reject in lab two

~~~powershell
python main.py submit B --lab two
python main.py review B --lab two
python main.py status B --lab two
~~~

Enter **reject**, **Sam**, and **Customer confirmed parcel arrived during review.** This new information is simulated by the reviewer. The original tracking snapshot stays unchanged. Expect REJECTED. The customer preview leaves out the internal reason.

![Rejection transcript](part10-reject.jpg)

Compare the [approval](approve.txt) and [rejection](reject.txt) transcripts. They show recorded CLI runs with scripted reviewer inputs echoed and long lines wrapped. Both used live File Search. No actual approval authority is granted.

## 5. Check what survived

Run the review command again. A completed review displays its result without asking for a second decision. Each lab stores one row per order in its own SQLite file. In a SQLite viewer open lab-one.sqlite or lab-two.sqlite and run:

~~~sql
SELECT order_id, days, evidence, status, reviewer, reason, decided_at
FROM reviews WHERE order_id = 'B';
~~~

- Blank input, a typo or an interrupted prompt leaves the review pending. Retry review. A mismatch during live submission stops creation.
- Reusing an order returns its saved state even if you add --live later. To repeat the demo, use a fresh extracted folder or close SQLite and rename the two lab files to keep your earlier results.
- A conditional UPDATE only changes PENDING rows. The timestamp is UTC. This is a local snapshot, not a tamper-proof audit log. Anyone with access can type an alias. A production service needs authenticated reviewers, role checks, current order evidence, a durable audit history and separate payment controls.
