import json
import os
from pathlib import Path


report_path = Path("test-results/e2e-results.json")
lines = ["## Playwright E2E result", ""]

if not report_path.is_file():
    lines.append("No Playwright JSON report was produced.")
else:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    stats = report.get("stats", {})
    unexpected = int(stats.get("unexpected", 0))
    expected = int(stats.get("expected", 0))
    lines.append(f"Expected: {expected}; unexpected: {unexpected}.")
    lines.append("")

    failures = []

    def visit(suites, parent_file=""):
        for suite in suites:
            filename = suite.get("file") or parent_file
            for spec in suite.get("specs", []):
                if spec.get("ok", True):
                    continue
                location = f"{filename}:{spec.get('line', '?')}" if filename else "unknown test file"
                message = "No failure message was included in the JSON report."
                for test in spec.get("tests", []):
                    for result in test.get("results", []):
                        if result.get("status") in {"passed", "skipped"}:
                            continue
                        errors = result.get("errors", [])
                        if errors and errors[0].get("message"):
                            message = errors[0]["message"].splitlines()[0][:300]
                            break
                    if message != "No failure message was included in the JSON report.":
                        break
                failures.append((location, spec.get("title", "unnamed test"), message))
            visit(suite.get("suites", []), filename)

    visit(report.get("suites", []))
    if failures:
        lines.extend(["Unexpected tests:", ""])
        for location, title, message in failures:
            lines.append(f"- `{location}` — {title}: {message}")
    elif unexpected:
        lines.append("The report has unexpected tests; inspect the Actions log for details.")
    else:
        lines.append("No unexpected tests.")

summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
if summary_path:
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write("\n".join(lines) + "\n")
else:
    print("\n".join(lines))
