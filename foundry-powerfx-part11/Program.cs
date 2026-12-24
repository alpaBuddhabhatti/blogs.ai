using Microsoft.PowerFx;
using Microsoft.PowerFx.Types;

var engine = new RecalcEngine();
string Load(string name) => File.ReadAllText(Path.Combine(AppContext.BaseDirectory, name));
var before = Load("before.fx");
var after = Load("route.fx");

string Run(string formula, string status, string reviewer)
{
    var local = FormulaValue.NewRecordFromFields(
        new NamedValue("Status", FormulaValue.New(status.Trim().ToUpperInvariant())),
        new NamedValue("HasReviewer", FormulaValue.New(!string.IsNullOrWhiteSpace(reviewer))));
    var inputs = FormulaValue.NewRecordFromFields(new NamedValue("Local", local));
    return engine.Eval(formula, inputs) is StringValue result
        ? result.Value : throw new InvalidOperationException("No valid route. Check the formula.");
}

if (args.Length == 3 && args[0] == "--record")
{
    var route = Run(after, args[1], args[2]);
    Console.WriteLine($"Saved status: {args[1]} | Reviewer present: {!string.IsNullOrWhiteSpace(args[2])}");
    Console.WriteLine($"Power Fx route: {route}");
    Console.WriteLine(route switch
    {
        "WAIT" => "Await a decision. No final reply.",
        "PAYMENT_REVIEW" => "Queue for a payment check. No payment issued.",
        "DECLINED" => "Preview a decline. No email sent.",
        _ => "Stop for a record check. No customer message."
    });
    return;
}
if (args.Length != 0)
    throw new ArgumentException("Use dotnet run or dotnet run -- --record STATUS REVIEWER");

Console.WriteLine("Order B  |  Power Fx comparison  |  Simulation only");
Console.WriteLine("ID  Status       Reviewer  Before          After           Expected        Test");
int count = 0, misses = 0, failed = 0;
foreach (var line in Load("cases.csv").Split('\n', StringSplitOptions.RemoveEmptyEntries).Skip(1))
{
    if (string.IsNullOrWhiteSpace(line)) continue;
    var fields = line.TrimEnd('\r').Split(',');
    if (fields.Length != 4) throw new FormatException("Use four plain comma-separated fields.");
    var (id, status, reviewer, expected) = (fields[0], fields[1], fields[2], fields[3]);
    var oldRoute = Run(before, status, reviewer);
    var newRoute = Run(after, status, reviewer);
    var test = newRoute == expected ? "PASS" : "FAIL";
    var display = string.IsNullOrWhiteSpace(status) ? "(blank)" : status;
    var who = string.IsNullOrWhiteSpace(reviewer) ? "-" : reviewer;
    Console.WriteLine($"{id,-4}{display,-13}{who,-10}{oldRoute,-16}{newRoute,-16}{expected,-16}{test}");
    count++;
    if (oldRoute != expected) misses++;
    if (newRoute != expected) failed++;
}
Console.WriteLine($"\nBefore: {count-misses}/{count} matched     After: {count-failed}/{count} matched");
if (failed != 0 || count == 0) Environment.ExitCode = 1;
