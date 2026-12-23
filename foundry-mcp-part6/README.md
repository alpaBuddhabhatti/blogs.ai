# Microsoft Foundry for Beginners · Part 6

Investigate an 18% electronics revenue decline using a local SQLite database, a Python MCP server and one Microsoft Agent Framework agent. All data is synthetic. Part 5’s 41% figure was a separate prompt-only exercise.

## Sample data and test results

Browse the synthetic [products](data/products.csv), [orders](data/orders.csv) and [inventory](data/inventory.csv). The CSVs are snapshots of the default dataset. Running `retail.py` generates SQLite records directly.

[Sales preview](images/sample-data.jpg) · [Unit tests](images/unit-tests.jpg) · [Live agent response](images/agent-results.jpg)

## Step 1. Set up the project and build the database

### 1.1. Install the prerequisites

This walkthrough uses Windows, PowerShell and Python 3.13. You can build the database, run SQL and test the MCP tools through Step 3 without an Azure account.

1. Install [Python 3.13 for Windows](https://www.python.org/downloads/windows/) with the Python launcher and [Visual Studio Code](https://code.visualstudio.com/).
2. In VS Code, press **Ctrl+Shift+X**, search for **Python** and install the extension published by Microsoft.
3. If you downloaded a ZIP, extract it first. Choose **File → Open Folder** and select the folder that directly contains `main.py`, `retail.py`, `show_data.py` and `requirements.txt`.
4. Choose **Terminal → New Terminal**. Use PowerShell for the commands below. Run one line at a time and wait for the prompt to return.

```powershell
Get-Location
Test-Path .\main.py
py -3.13 --version
```

You should see the project folder, `True` and Python 3.13.x. If Windows can’t find `py`, restart VS Code after installing Python and check that the Python launcher is installed.

### 1.2. When do I need Set-Location?

I initially opened my parent `Blog` folder in VS Code. That folder has its own virtual environment, so even a prompt showing `(.venv)` can be misleading.

If `Test-Path .\main.py` returned `True` in the Part 6 folder, skip this command. If you opened the parent folder, move down one level.

```powershell
Set-Location .\foundry-mcp-part6
```

That’s the same as `cd .\foundry-mcp-part6`. If you saved the project elsewhere, use its actual path. Opening the Part 6 folder directly saves you this step in new terminals.

**Set-Location changes where PowerShell looks for files. Activating a virtual environment changes which Python installation runs them.** Changing folders alone can leave the previous project’s Python active.

### 1.3. Create a virtual environment and select it in VS Code

A virtual environment keeps this project’s Python packages separate from your other projects. Run the first command once. Skip it if this project already has a working `.venv`.

```powershell
py -3.13 -m venv .venv
```

Press **Ctrl+Shift+P**, choose **Python: Select Interpreter**, then select the Python executable inside this project’s `.venv\Scripts` folder. Open a **new** terminal. If VS Code hasn’t activated the environment, run this from the Part 6 folder.

```powershell
.\.venv\Scripts\Activate.ps1
```

Check which interpreter the terminal will use.

```powershell
python -c "import sys; print(sys.executable)"
```

The path should end in `foundry-mcp-part6\.venv\Scripts\python.exe`. If you see `Blog\.venv` instead, activate the environment inside Part 6.

If PowerShell blocks activation, you can still run every command below. Replace `python` with `.\.venv\Scripts\python.exe`. For example, run `.\.venv\Scripts\python.exe show_data.py`. You can leave your PowerShell security settings unchanged.

### 1.4. Install the packages and generate the sample data

```powershell
python -m pip install -r requirements.txt
python retail.py
Test-Path .\retail.sqlite
```

Look for `Sample database ready` followed by the database path, then `True`. Running `retail.py` again resets the three lab tables. Skip regeneration if you want to keep changes you’ve made to the sample data.

Open retail.py. It creates a SQLite file with three tables. **Orders** tells us what sold, where and when. **Products** gives us the unit price. **Inventory** records how many units were on hand each day.

Why keep inventory separate? A store can sell zero tablets on a Tuesday because nobody wanted one. It can also sell zero because the shelf was empty. An orders table alone can’t distinguish those cases.

## Step 2. Give the agent two ways to ask for evidence

Model Context Protocol (MCP) gives our application a standard way to discover and call tools. In server.py, we describe each tool with a Python function and a docstring. The MCP server makes those functions available to a client.

Our first tool, **compare_sales**, joins orders to products and multiplies units by price. Here’s the calculation for one month.

```sql
SELECT sku, store, SUM(units * price_gbp) AS revenue
FROM orders JOIN products USING (sku)
WHERE day BETWEEN '2026-09-01' AND '2026-09-30'
GROUP BY sku, store;
```

The full tool returns both months side by side, calculates the change and adds a total row.

The second tool, **stockout_history**, counts days with zero stock for each product and store. The decorator is what exposes the function to the MCP client.

```python
@server.tool()
def stockout_history() -> list[dict]:
    """Count daily zero-stock observations by product and store."""
    return query("""
        SELECT sku, store, sum(on_hand = 0) AS zero_days
        FROM inventory
        GROUP BY sku, store
    """)
```

This shortened example counts both months together. The project splits them into August and September so we can spot a change. Both tools open the database in read-only mode and use predefined queries.

## Step 3. Test the database, Python files and MCP tools

### 3.1. Preview the data in VS Code

In the PowerShell terminal, run this command from the activated Part 6 environment.

```powershell
python show_data.py
```

You can also open `show_data.py` in the editor and click **▶ Run Python File**. You should see both product prices, sample rows from store 1 and a revenue summary covering all ten stores.

- **products** has 2 rows. Headphones cost £100 and a tablet costs £200.
- **orders** has 1,380 rows. Each order in this exercise records one unit sold.
- **inventory** has 1,220 rows. That’s 61 days × 10 stores × 2 products.

### 3.2. Open the database and find its tables

Let’s check what the Python script just showed us. Python 3.13 includes a SQLite console, so we can stay inside VS Code.

```powershell
python -m sqlite3 retail.sqlite
```

The prompt changes from `PS ...>` to `sqlite>`. You’re now talking to the database. Type the SQL statements below one at a time, including the final semicolon. Leave out the prompt itself.

```sql
SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;
```

You should see `inventory`, `orders` and `products`. If the list is empty, type `.quit`, check your folder and confirm that Step 1.4 created the database there. SQLite can create an empty file if you enter the wrong filename.

### 3.3. Read the rows with SELECT *

The pattern is `SELECT * FROM table_name;`. Replace `table_name` with an actual table name. The star asks for every column. Start with the smallest table.

```sql
SELECT * FROM products ORDER BY sku;
```

```text
('Headphones', 100)
('Tablet', 200)
```

Now try the orders table. `LIMIT 3` keeps the other 1,377 orders out of your terminal.

```sql
SELECT * FROM orders ORDER BY id LIMIT 3;
```

```text
(1, '2026-08-01', 1, 'Tablet', 1)
(2, '2026-08-02', 1, 'Tablet', 1)
(3, '2026-08-03', 1, 'Tablet', 1)
```

Read each row from left to right as order ID, date, store number, product and units sold.

Now use `WHERE` to look at one product in one store over two days.

```sql
SELECT * FROM inventory
WHERE store = 1 AND sku = 'Tablet'
  AND day BETWEEN '2026-09-12' AND '2026-09-13'
ORDER BY day;
```

```text
('2026-09-12', 1, 'Tablet', 20)
('2026-09-13', 1, 'Tablet', 0)
```

The last column is stock on hand. Store 1 recorded 20 tablets on September 12 and zero on September 13. That tells us when the stockout appeared in the records. It doesn’t tell us how many shoppers wanted to buy a tablet that day.

### 3.4. Calculate the revenue yourself

Join each order to its product price, multiply by the number of units and add the results for each month. `substr(day, 1, 7)` extracts the year and month from the date.

```sql
SELECT substr(day, 1, 7), SUM(units * price_gbp)
FROM orders JOIN products USING (sku)
GROUP BY 1 ORDER BY 1;
```

```text
('2026-08', 100000)
('2026-09', 82000)
```

We now have a figure to check against the agent’s answer. Revenue fell by £18,000. Divide that by August’s £100,000 and you get **18%**.

### 3.5. Return to PowerShell and test MCP

At the `sqlite>` prompt, type the following on its own line, without a semicolon.

```text
.quit
```

Once you see the PowerShell prompt again, run these commands.

```powershell
python -m unittest -v
python main.py --offline
```

The first command should report **Ran 2 tests** and **OK**. The tests use temporary databases, so your workshop data stays intact.

The second command starts the MCP server and calls both tools without contacting Azure. Look for `compare_sales` and `stockout_history`. The `ALL` row should match your SQL totals. Don’t add that row to the individual sales rows or you’ll count the revenue twice.

For store 1, tablet revenue fell from £5,000 to £2,000. The inventory report shows 18 September days with zero tablets. Stores 2, 3 and 4 show the same pattern.

Four stores times £3,000 gives us £12,000. **Where did the other £6,000 go?**

![Both automated tests passing in VS Code](images/unit-tests.jpg)

## Step 4. Connect the agent to Microsoft Foundry

For this step, install the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli-windows) and restart VS Code if you just installed it. Use an existing Foundry project and a model deployment that supports tool calling. Model usage can incur charges. Sign in with the Azure CLI and configure your local settings.

```powershell
az login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

In .env, enter your Foundry project endpoint under FOUNDRY_PROJECT_ENDPOINT and your deployment name under FOUNDRY_MODEL. Keep this file private.

In main.py, Microsoft Agent Framework launches the Python server using the same interpreter as the agent. The two processes communicate through standard input and output. There’s no web server to host.

```python
async with MCPStdioTool(
    name="Retail",
    command=sys.executable,
    args=[str(ROOT / "server.py")],
    load_prompts=False,
) as tools:
    agent = client.as_agent(
        name="RetailAnalyst",
        tools=[tools],
        instructions="Call both tools. Separate observations from possible causes.",
    )
    response = await agent.run(QUESTION)
    print(response.text)
```

This excerpt uses the Foundry client configured in main.py. The model receives the tool results. SQLite runs on your machine.

### 4.1. Run the Python file in your virtual environment

Use the PowerShell terminal from Step 3. If you reopened VS Code, check the interpreter path as shown in Step 1.3. You only need to activate the existing environment. You don’t have to recreate it or reinstall the packages.

```powershell
python main.py
```

Alternatively, open `main.py` and click **▶ Run Python File**. VS Code may display the full interpreter path automatically. You don’t need to type it yourself.

You’ll see the same table preview from Step 3, followed by the question and the agent’s response. The preview is for us. The agent gets its evidence through the MCP tools.

Here’s the entire business question we send.

> Why did September electronics revenue fall compared with August 2026?

Notice what’s missing. We haven’t told the agent the percentage, the product names or which stores ran out of stock.

![Live agent response](images/agent-results.jpg)

## Check the evidence

![Stock levels and monthly revenue](images/sample-data.jpg)

| Product | August 2026 | September 2026 | Change | September zero-stock observations |
| --- | ---: | ---: | ---: | --- |
| Tablets | £50,000 | £38,000 | −£12,000 | 18 days each in stores 1–4 |
| Headphones | £50,000 | £44,000 | −£6,000 | None |
| Total | £100,000 | £82,000 | −18% | 72 store-days |

The sales report ends with an ALL row. Exclude it when summing the detail. Match inventory on sku and store. The £12,000 is an observed difference, not an estimate of lost demand.

If login fails, check the active tenant and subscription. For a missing deployment, check FOUNDRY_MODEL against the deployment name in your project. If the agent gives different totals, compare with the offline reports before accepting the answer.

## Extend the lab

Change the September headphone units in retail.py by setting `september_headphones=50`, regenerate the data and run offline again. The drop becomes 12%. Restore 44 and reseed before running the original tests.

[Part 5](https://medium.com/@meetalpa/part-5-microsoft-foundry-for-beginners-build-a-code-first-multi-agent-workflow-with-microsoft-162d5660fce0) · [Microsoft local MCP tool guide](https://learn.microsoft.com/en-us/agent-framework/agents/tools/local-mcp-tools)





