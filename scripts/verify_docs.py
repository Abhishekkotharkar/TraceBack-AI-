"""Verify Phase 00 documentation without changing files or starting services."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
FENCE = chr(96) * 3


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], text=True, capture_output=True, check=False
    )


def expand_requirements(text: str) -> set[str]:
    found = set(re.findall(r"\bTB-\d{3}\b", text))
    for first, last in re.findall(r"TB-(\d{3})\s*[–-]\s*TB-(\d{3})", text):
        found.update(f"TB-{n:03d}" for n in range(int(first), int(last) + 1))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-confidential", action="store_true",
        help="Also require and validate local-only confidential Markdown.",
    )
    args = parser.parse_args()
    manifest = json.loads((ROOT / "docs/documentation_manifest.json").read_text(encoding="utf-8"))
    public = manifest["requested_public_markdown"] + manifest["supporting_markdown"]
    private = manifest["requested_private_markdown"]
    paths = public + (private if args.include_confidential else [])
    errors: list[str] = []
    texts: dict[str, str] = {}
    link_count = 0
    diagrams = 0

    if len(paths) != len(set(paths)):
        errors.append("Duplicate paths in documentation manifest.")
    for folder in manifest["required_directories"]:
        if folder == "confidential" and not args.include_confidential:
            continue
        if not (ROOT / folder).is_dir():
            errors.append(f"Missing required directory: {folder}")

    for name in paths:
        file = ROOT / name
        if not file.is_file():
            errors.append(f"Missing required document: {name}")
            continue
        content = file.read_text(encoding="utf-8")
        texts[name] = content
        if not content.startswith("# ") or len(content.strip()) < 180:
            errors.append(f"Missing heading or insufficient document content: {name}")
        if re.search(r"^\s*(TODO|TBD|lorem ipsum|coming soon)\s*[.!]?\s*$", content, re.I | re.M):
            errors.append(f"Placeholder-only line: {name}")
        if len(re.findall("^" + FENCE, content, re.M)) % 2:
            errors.append(f"Unbalanced fenced code blocks: {name}")
        diagrams += len(re.findall("^" + FENCE + r"mermaid\s*$", content, re.M))
        prose = re.sub(FENCE + ".*?" + FENCE, "", content, flags=re.S)
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", prose):
            target = target.strip().split(' "', 1)[0].strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            link_count += 1
            dest = (file.parent / unquote(parsed.path)).resolve() if parsed.path else file
            if not dest.is_relative_to(ROOT):
                errors.append(f"Link escapes workspace: {name} -> {target}")
            elif not dest.exists():
                errors.append(f"Broken relative link: {name} -> {target}")
            if parsed.fragment and dest.is_file() and dest.suffix.lower() == ".md":
                headings = re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", dest.read_text(encoding="utf-8"), re.M)
                slugs = {
                    re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
                    for heading in headings
                }
                if unquote(parsed.fragment) not in slugs:
                    errors.append(f"Unknown link heading: {name} -> {target}")

    expected = set(manifest["requirements"])
    registry = texts.get("REQUIREMENTS.md", "")
    rows = re.findall(r"^\| (TB-\d{3}) \|", registry, re.M)
    if set(rows) != expected or any(n != 1 for n in Counter(rows).values()):
        errors.append("Canonical requirement table must contain each expected ID exactly once.")
    acceptance = texts.get("docs/testing/ACCEPTANCE_CRITERIA.md", "")
    cases = re.findall(r"^\| (AT-(\d{3})) \| (TB-\d{3}) \|", acceptance, re.M)
    if {case[2] for case in cases} != expected or len(cases) != len(expected):
        errors.append("Acceptance coverage is incomplete or duplicated.")
    if any("TB-" + case[1] != case[2] for case in cases):
        errors.append("Acceptance IDs do not match requirement IDs.")

    for name, content in texts.items():
        unknown = expand_requirements(content) - expected
        if unknown:
            errors.append(f"Unknown requirement references in {name}: {sorted(unknown)}")

    task_ids: list[str] = []
    implementation_coverage: set[str] = set()
    for number in range(manifest["phase_count"]):
        name = f"docs/management/PHASE_{number:02d}.md"
        content = texts.get(name, "")
        tasks = re.findall(r"^\| (P\d{2}-\d{2}) \|", content, re.M)
        if len(tasks) < 3:
            errors.append(f"Phase has insufficient concrete task coverage: {name}")
        if any(not task.startswith(f"P{number:02d}-") for task in tasks):
            errors.append(f"Incorrect task prefix: {name}")
        if "## Exit gate" not in content or "## Verification evidence" not in content:
            errors.append(f"Phase gate/evidence missing: {name}")
        if number:
            implementation_coverage |= expand_requirements(content)
            if number > 1 and number not in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13) and "**Status:** Not started." not in content:
                errors.append(f"Implementation phase incorrectly marked started: {name}")
            if number == 4 and "**Status:** In progress;" not in content:
                errors.append("Phase 04 status must reflect its in-progress evidence.")
            if number == 5 and "**Status:** In progress;" not in content:
                errors.append("Phase 05 status must reflect its in-progress evidence.")
            if number == 6 and "**Status:** In progress;" not in content:
                errors.append(f"Phase {number:02d} status must reflect its in-progress evidence.")
            if number == 8 and "**Status:** In progress;" not in content:
                errors.append("Phase 08 status must reflect its in-progress evidence.")
            if number == 9 and "**Status:** In progress;" not in content:
                errors.append("Phase 09 status must reflect its in-progress evidence.")
            if number == 10 and "**Status:** In progress;" not in content:
                errors.append("Phase 10 status must reflect its in-progress evidence.")
            if number == 11 and "**Status:** In progress;" not in content:
                errors.append("Phase 11 status must reflect its in-progress evidence.")
            if number == 12 and "**Status:** In progress;" not in content:
                errors.append("Phase 12 status must reflect its in-progress evidence.")
            if number == 13 and "**Status:** In progress;" not in content:
                errors.append("Phase 13 status must reflect its in-progress evidence.")
            if number == 1 and "UI/UX design complete" not in content:
                errors.append("Phase 01 UI/UX completion status missing.")
        task_ids.extend(tasks)
    backlog = texts.get("docs/management/TASK_BACKLOG.md", "")
    backlog_ids = re.findall(r"^\| (P\d{2}-\d{2}) \|", backlog, re.M)
    if Counter(task_ids) != Counter(backlog_ids):
        errors.append("Task backlog and phase tasks differ.")
    if len(task_ids) != len(set(task_ids)):
        errors.append("Duplicate phase task IDs.")
    if implementation_coverage != expected:
        errors.append(f"Implementation-phase coverage differs: {sorted(expected - implementation_coverage)}")

    if "[AGENTS.md](AGENTS.md)" not in texts.get("agent.md", ""):
        errors.append("agent.md does not reference authoritative AGENTS.md.")
    if "single normative source" not in registry:
        errors.append("Requirement source-of-truth declaration missing.")
    if "do not deploy to production or publish apps without separate explicit approval" not in texts.get("AGENTS.md", "").casefold():
        errors.append("Current phase authorization boundary missing.")

    repo = git("rev-parse", "--show-toplevel")
    if repo.returncode or Path(repo.stdout.strip()).resolve() != ROOT:
        errors.append("Git repository is not rooted in the intended workspace.")
    excluded = git("check-ignore", "--no-index", *private)
    excluded_ok = not excluded.returncode and set(excluded.stdout.splitlines()) == set(private)
    if not excluded_ok:
        errors.append("Not every confidential document is excluded by Git.")
    tracked = git("ls-files", "--", "confidential")
    tracked_ok = not tracked.returncode and not tracked.stdout.strip()
    if not tracked_ok:
        errors.append("Confidential files are tracked or Git tracking check failed.")

    actual_public = {
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*.md")
        if ".git" not in path.relative_to(ROOT).parts
        and path.relative_to(ROOT).parts[0] != "competition_evidence"
        and ".pytest_cache" not in path.relative_to(ROOT).parts
        and "__pycache__" not in path.relative_to(ROOT).parts
        and "confidential" not in path.relative_to(ROOT).parts
        and "node_modules" not in path.relative_to(ROOT).parts
        and ".next" not in path.relative_to(ROOT).parts
        and "test-results" not in path.relative_to(ROOT).parts
        and "playwright-report" not in path.relative_to(ROOT).parts
    }
    unexpected = actual_public - set(public)
    if unexpected:
        errors.append(f"Markdown files missing from the inventory: {sorted(unexpected)}")

    result = {
        "status": "PASS" if not errors else "FAIL",
        "requested_public_markdown": len(manifest["requested_public_markdown"]),
        "requested_private_markdown": len(private),
        "supporting_markdown": len(manifest["supporting_markdown"]),
        "validated_markdown": len(texts),
        "relative_links_checked": link_count,
        "mermaid_blocks_checked_for_fences": diagrams,
        "requirements": len(rows),
        "acceptance_cases_planned": len(cases),
        "phases": manifest["phase_count"],
        "phase_tasks": len(task_ids),
        "confidential_ignored_and_untracked": excluded_ok and tracked_ok,
        "product_tests_run": 0,
        "errors": errors,
    }
    print(json.dumps(result, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
