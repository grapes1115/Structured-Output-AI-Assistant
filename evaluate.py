"""Run all datasets and write reports/evaluation_report.md."""
import json
from router import ROOT, MODE, route, parse_response, ValidationError

def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))

def cell(value):
    text = repr(value) if not str(value).strip() else str(value).replace("\n", "\\n")
    return (text[:70] + "...") if len(text) > 70 else text.replace("|", "\\|")

def outcome(out):
    return out["result"]["category"] if out["status"] == "ok" else out["error"]

def response_outcome(raw):
    try:
        return parse_response(raw)["category"]
    except ValidationError as error:
        return str(error)

def section(title, rows):
    passed = sum(e == a for _, e, a in rows)
    lines = [f"## {title}: {passed}/{len(rows)} passed", "", "| Input | Expected | Actual | Result |", "|---|---|---|---|"]
    lines += [f"| {cell(i)} | {e} | {a} | {'PASS' if e == a else 'FAIL'} |" for i, e, a in rows]
    return lines + [""]

def main():
    out = ["# Evaluation report", "", f"Execution mode: {MODE}.", "",
           "All 'actual' values are simulated. They do not measure any language model.",
           "The mock ignores prompt wording, so v1 and v2 cannot be compared by accuracy here.", ""]
    for title, file in (("Development set", "dev_set.json"), ("Held-out set", "heldout_set.json")):
        for version in ("v1", "v2"):
            rows = [(r["message"], r["expected"], outcome(route(r["message"], version))) for r in load(file)]
            out += section(f"{title}, prompt {version}", rows)
    out += section("Invalid and guardrail inputs", [(r["input"], r["expected"], outcome(route(r["input"]))) for r in load("invalid_inputs.json")])
    out += section("Invalid model responses (hand-written fixtures)", [(r["raw"], r["expected"], response_outcome(r["raw"])) for r in load("invalid_responses.json")])
    (ROOT / "reports" / "evaluation_report.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(l for l in out if l.startswith("## ")))

if __name__ == "__main__":
    main()
