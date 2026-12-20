import json
import os
import re
from pathlib import Path


report_path = Path(os.environ.get("PLAYWRIGHT_JSON_REPORT", "test-results/e2e-results.json"))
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
                            message = " | ".join(part.strip() for part in errors[0]["message"].splitlines() if part.strip())[:700]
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
            file_path, _, line_number = location.rpartition(":")
            normalized = file_path.replace("\\", "/")
            marker = normalized.rfind("apps/web/")
            if marker >= 0:
                normalized = normalized[marker:]
            elif normalized.startswith("tests/"):
                normalized = f"apps/web/{normalized}"
            else:
                normalized = "apps/web/tests/e2e/web.spec.ts"
            detail = f"{title}: {message}"
            detail = re.sub(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "<redacted token>", detail)
            detail = re.sub(r"(?i)\b(password|passphrase|secret|authorization|cookie|token)\b\s*[:=]\s*\S+", r"\1=<redacted>", detail)[:300]
            property_escape = lambda value: value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A").replace(":", "%3A").replace(",", "%2C")
            message_escape = lambda value: value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            print(f"::warning file={property_escape(normalized)},line={property_escape(line_number)},title={property_escape('Playwright E2E failure')}::{message_escape(detail)}")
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
