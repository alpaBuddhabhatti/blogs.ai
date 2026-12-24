using Microsoft.PowerFx;
using Microsoft.PowerFx.Types;

if (args.Length != 2) throw new ArgumentException("Supply status and reviewer presence.");
var local = FormulaValue.NewRecordFromFields(
    new NamedValue("Status", FormulaValue.New(args[0].Trim().ToUpperInvariant())),
    new NamedValue("HasReviewer", FormulaValue.New(bool.Parse(args[1]))));
var inputs = FormulaValue.NewRecordFromFields(new NamedValue("Local", local));
var formula = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "route.fx"));
var output = new RecalcEngine().Eval(formula, inputs);
if (output is not StringValue route) throw new InvalidOperationException("Invalid route");
Console.WriteLine(route.Value);
