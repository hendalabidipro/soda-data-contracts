"""Verify every contract of one layer and write a JSON report.

  uv run python scripts/run_contracts.py raw     # gate before dbt build
  uv run python scripts/run_contracts.py marts   # reconciliation after dbt build
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SODA_CORE_TELEMETRY_ENABLED", "false")

from soda_core.contracts import verify_contract_locally  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATASOURCE = str(ROOT / "soda" / "datasource_postgres.yml")
REPORTS = ROOT / "reports"


def clean_diagnostics(values):
    """Keep the numbers that explain a failure, rounded."""
    out = {}
    for k, v in (values or {}).items():
        if k.endswith("rows_tested") or (k == "missing_count" and v == 0):
            continue
        out[k] = round(v, 3) if isinstance(v, float) else v
    return out


def run_layer(layer):
    contracts = sorted((ROOT / "soda" / "contracts" / layer).glob("*.yml"))
    report = {"layer": layer, "contracts": [], "failed_checks": [], "errors": []}

    for path in contracts:
        rel = str(path.relative_to(ROOT))
        result = verify_contract_locally(data_source_file_path=DATASOURCE, contract_file_path=str(path))

        n_checks = n_failed = 0
        for cvr in result.contract_verification_results:
            for cr in cvr.check_results:
                n_checks += 1
                if cr.is_failed:
                    n_failed += 1
                    attrs = cr.check.attributes or {}
                    report["failed_checks"].append({
                        "contract": rel,
                        "dataset": cvr.contract.dataset_name,
                        "column": cr.check.column_name,
                        "check": cr.check.name,
                        "owner": attrs.get("owner"),
                        "purpose": attrs.get("purpose"),
                        "severity": attrs.get("severity"),
                        "diagnostics": clean_diagnostics(cr.diagnostic_metric_values)
                        or {"measured_value": None if cr.threshold_value is None else float(cr.threshold_value)},
                    })
        if result.has_errors:
            report["errors"].append({"contract": rel, "error": result.get_errors_str()})
        report["contracts"].append({"contract": rel, "checks": n_checks, "failed": n_failed})

    return report


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in {"raw", "marts"}:
        sys.exit("usage: run_contracts.py raw|marts")
    layer = sys.argv[1]
    report = run_layer(layer)

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / f"{layer}.json").write_text(json.dumps(report, indent=2, default=str))

    total = sum(c["checks"] for c in report["contracts"])
    print(f"\n== {layer}: {total} checks, {len(report['failed_checks'])} failed, {len(report['errors'])} contract errors ==")
    for f in report["failed_checks"]:
        col = f".{f['column']}" if f["column"] else ""
        print(f"  [{f['severity']}] {f['dataset']}{col} - {f['check']} (owner: {f['owner']}) {f['diagnostics']}")
    for e in report["errors"]:
        print(f"  [error] {e['contract']}: {e['error']}")

    sys.exit(1 if report["failed_checks"] or report["errors"] else 0)


if __name__ == "__main__":
    main()