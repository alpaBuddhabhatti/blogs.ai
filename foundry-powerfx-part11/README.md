# Part 11 · Conditional branching with Power Fx

A pending refund was accidentally routed to a decline in the first formula. Compare [before.fx](before.fx) and [route.fx](route.fx) with ten fictional reviews, then optionally read Order B from [Part 10](../foundry-approvals-part10/).

![Four routes from a saved review](part11-workflow.png)

## 1. Start here

This local lab runs the [Microsoft Power Fx interpreter](https://www.nuget.org/packages/Microsoft.PowerFx.Interpreter/1.8.1) in a small C# console app. The branching logic is in the .fx files. No Azure subscription, model, credentials or Python environment is required for the ten cases. No messages, tasks or payments are sent.

1. Install [VS Code](https://code.visualstudio.com/download) and the [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0). Choose the SDK, which includes the build tools. Restart VS Code after installing.
2. On the [repository page](https://github.com/alpaBuddhabhatti/blogs.ai) choose Code → Download ZIP. Extract it, then File → Open Folder → foundry-powerfx-part11.
3. Open Terminal → New Terminal. Check that you see Refunds.csproj in this folder. Run the following commands one at a time.

~~~powershell
dotnet --list-sdks
dotnet restore
dotnet run
~~~

Expect a 10.x SDK. Restore downloads the pinned interpreter and dependencies from NuGet. The first run may take longer. No VS Code extensions are required.

## 2. Compare the two formulas

[Program.cs](Program.cs) trims and uppercases the status, maps a nonblank reviewer to true and passes those values in a record named Local. It evaluates both formulas against each row in [cases.csv](cases.csv). The first matching condition in [Power Fx If](https://learn.microsoft.com/en-us/power-platform/power-fx/reference/function-if) wins.

~~~powerfx
If(
    Local.Status = "PENDING", "WAIT",
    !Local.HasReviewer, "CHECK_RECORD",
    Local.Status = "APPROVED", "PAYMENT_REVIEW",
    Local.Status = "REJECTED", "DECLINED",
    "CHECK_RECORD"
)
~~~

| Input | Expected route | What the preview means |
|---|---|---|
| PENDING with or without a reviewer | WAIT | Keep waiting for a final decision |
| APPROVED with reviewer | PAYMENT_REVIEW | Ready for a separate payment check |
| REJECTED with reviewer | DECLINED | Preview the decline |
| Final decision without reviewer | CHECK_RECORD | Stop and verify who decided |
| Unrecognised or blank status | CHECK_RECORD | Stop and investigate |

The first formula matched 3 of 10 expected routes. The revised formula matched 10 of 10. See [raw output](results.txt). PASS refers to the revised formula. These are deliberately selected test cases, not an accuracy estimate. A reviewer name alone cannot establish identity or permission.

![Ten test cases in VS Code](part11-results.jpg)

## 3. Try one order

~~~powershell
dotnet run -- --record PENDING Alex
dotnet run -- --record APPROVED Alex
dotnet run -- --record REJECTED Sam
dotnet run -- --record CANCELLED Alex
~~~

To reproduce the bug, compare rows 01 and 04. To add a test, append a row such as **11,ON_HOLD,Alex,CHECK_RECORD** and run dotnet run again. Use four plain fields with no embedded commas. A mismatch in the revised formula sets a nonzero exit code.

## 4. Optional SQLite test

Install [Python 3](https://www.python.org/downloads/) if necessary. No pip packages are required. Build once before the Python commands. These examples use PowerShell.

~~~powershell
dotnet build
python test_bridge.py
~~~

[test_bridge.py](test_bridge.py) creates temporary SQLite records, exercises all four routes, checks an unknown status and confirms a missing order stops before a reply. See [the output](branches.txt).

![Branch previews in VS Code](part11-branches.jpg)

To try your own Part 10 labs, first submit Order B there. Then run these commands in the Part 11 folder, adjusting the paths to your actual files.

~~~powershell
python from_part10.py ..\foundry-approvals-part10\lab-one.sqlite
python from_part10.py ..\foundry-approvals-part10\lab-two.sqlite
~~~

The [reader](from_part10.py) opens each database read-only. It passes status and reviewer presence to the local interpreter. It never forwards notes or reviewer names. A pending request stays WAIT. An approved example with a reviewer returns PAYMENT_REVIEW. A rejected example with a reviewer returns DECLINED.

## Tips

- If dotnet cannot find the project, open the folder containing Refunds.csproj. If restore fails, check NuGet access.
- Run dotnet build again after editing the formula if using the SQLite reader. It uses the existing build.
- Missing order and missing status are different. No row stops the reader. An existing row with a blank status reaches CHECK_RECORD.
- This exercise illustrates the decision step locally. There is no deployed Azure workflow. See [Microsoft’s Foundry workflow guidance](https://learn.microsoft.com/en-us/azure/ai-foundry/agents/concepts/workflow) for the visual designer retirement and migration options.
