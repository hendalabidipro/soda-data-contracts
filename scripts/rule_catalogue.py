"""Generate docs/rule_catalogue.md from the contracts.

  uv run python scripts/rule_catalogue.py           # write the catalogue
  uv run python scripts/rule_catalogue.py --check   # CI: fail if incomplete or out of date
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "soda" / "contracts"
OUTPUT = ROOT / "docs" / "rule_catalogue.md"
REQUIRED = ("owner", "purpose", "severity")


def condition(check_type, body):
    if check_type == "invalid":
        if "valid_values" in body:
            return "in " + ", ".join(map(str, body["valid_values"]))
        if "valid_reference_data" in body:
            ref = body["valid_reference_data"]
            return f"exists in {ref['dataset'].split('/', 2)[-1]}.{ref['column']}"
        if "valid_format" in body:
            return f"matches {body['valid_format']['name']} format"
        parts = []
        if "valid_min" in body:
            parts.append(f">= {body['valid_min']}")
        if "valid_max" in body:
            parts.append(f"<= {body['valid_max']}")
        return " and ".join(parts)
    if check_type == "freshness":
        t = body.get("threshold", {})
        return f"max({body.get('column')}) younger than {t.get('must_be_less_than')} {t.get('unit')}(s)"
    if check_type == "metric":
        t = body.get("threshold", {})
        if "must_be_less_than" in t:
            return f"source vs target difference < {t['must_be_less_than']}"
        return f"source vs target difference = {t.get('must_be', 0)}"
    return {"missing": "no nulls", "duplicate": "no duplicates",
            "schema": "columns and types as declared", "row_count": "at least 1 row"}.get(check_type, check_type)


def iter_checks():
    paths = sorted(CONTRACTS.rglob("*.yml"), key=lambda p: (p.parent.name != "raw", p.name))
    for path in paths:
        contract = yaml.safe_load(path.read_text())
        dataset = contract["dataset"].split("/", 2)[-1].replace("/", ".")
        for column in contract.get("columns", []):
            for check in column.get("checks", []) or []:
                ((check_type, body),) = check.items()
                yield path, path.parent.name, dataset, column["name"], check_type, body or {}
        for check in contract.get("checks", []) or []:
            ((check_type, body),) = check.items()
            yield path, path.parent.name, dataset, None, check_type, body or {}


def build():
    rows, problems = [], []
    for path, layer, dataset, column, check_type, body in iter_checks():
        attrs = body.get("attributes", {})
        missing = [k for k in REQUIRED if not attrs.get(k)]
        if missing:
            problems.append(f"{path.relative_to(ROOT)}: '{body.get('name', check_type)}' has no {', '.join(missing)}")
        rows.append((layer, dataset, column or "(table)", body.get("name", check_type), check_type,
                     condition(check_type, body), attrs.get("owner", ""), attrs.get("severity", ""),
                     attrs.get("purpose", "")))

    owners = sorted({r[6] for r in rows if r[6]})
    lines = [
        "# Data quality rule catalogue", "",
        "Generated from `soda/contracts/` by `scripts/rule_catalogue.py`. Do not edit by hand.", "",
        f"**{len(rows)} rules** across {len({r[1] for r in rows})} datasets, owned by: {', '.join(owners)}.", "",
        "- **raw** rules run before `dbt build` and block it on failure.",
        "- **marts** rules run after `dbt build` and reconcile the target with the source.", "",
        "| Layer | Dataset | Column | Rule | Type | Condition | Owner | Severity | Purpose |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    lines += ["| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |" for r in rows]
    return "\n".join(lines) + "\n", problems


def main():
    content, problems = build()
    if "--check" in sys.argv:
        if not OUTPUT.exists() or OUTPUT.read_text() != content:
            problems.append("docs/rule_catalogue.md is out of date: run scripts/rule_catalogue.py")
        for p in problems:
            print(f"ERROR {p}")
        sys.exit(1 if problems else 0)

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(content)
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({content.count(chr(10)) - 11} rules)")
    for p in problems:
        print(f"WARNING {p}")


if __name__ == "__main__":
    main()