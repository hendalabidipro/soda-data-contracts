"""Route contract failures to alerts, grouped by owner."""

import json
import os
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def load_failures():
    failures, errors = [], []
    for path in sorted(REPORTS.glob("*.json")):
        report = json.loads(path.read_text())
        failures += report["failed_checks"]
        errors += report["errors"]
    return failures, errors


def build_markdown(failures, errors):
    lines = ["## Data contract failures", "",
             f"**{len(failures)} failed check(s)**. dbt build was blocked or its output was not published.", ""]
    by_owner = defaultdict(list)
    for f in failures:
        by_owner[f["owner"] or "unassigned"].append(f)

    for owner, items in sorted(by_owner.items()):
        lines += [f"### Owner: {owner}", "",
                  "| Severity | Dataset | Check | Why it matters | Measured |", "|---|---|---|---|---|"]
        for f in sorted(items, key=lambda x: ORDER.get(x["severity"], 9)):
            target = f["dataset"] + (f".{f['column']}" if f["column"] else "")
            measured = ", ".join(f"{k}={v}" for k, v in f["diagnostics"].items()) or "-"
            lines.append(f"| {f['severity']} | `{target}` | {f['check']} | {f['purpose']} | {measured} |")
        lines.append("")

    if errors:
        lines += ["### Contracts that could not be evaluated", ""]
        lines += [f"- `{e['contract']}`: {e['error']}" for e in errors]
    return "\n".join(lines)


def post_to_slack(failures):
    url = os.getenv("SLACK_WEBHOOK_URL")
    if not url:
        print("SLACK_WEBHOOK_URL not set: skipping Slack.")
        return
    text = f":rotating_light: Data contracts failed: {len(failures)} check(s)\n" + "\n".join(
        f"• [{f['severity']}] {f['dataset']} {f['check']} → {f['owner']}" for f in failures[:10])
    req = urllib.request.Request(url, data=json.dumps({"text": text}).encode(),
                                 headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=10)


def main():
    failures, errors = load_failures()
    if not failures and not errors:
        print("No contract failures: nothing to alert.")
        return

    md = build_markdown(failures, errors)
    (REPORTS / "alert.md").write_text(md)          # body of the GitHub issue in CI
    print(md)

    summary = os.getenv("GITHUB_STEP_SUMMARY")      # set automatically by GitHub Actions
    if summary:
        with open(summary, "a") as fh:
            fh.write(md + "\n")

    post_to_slack(failures)


if __name__ == "__main__":
    main()