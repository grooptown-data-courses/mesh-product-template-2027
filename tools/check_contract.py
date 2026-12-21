#!/usr/bin/env python3
"""Contract check of this data product: run it in CI, in the DAG after `dbt build`, and before every PR.

    python tools/check_contract.py --registry <path to your mesh registry>            # registry CI on the contract
    python tools/check_contract.py --registry <...> --duckdb product.duckdb          # + the built table vs the contract

1. Registry CI: copies the registry's tools/ and mesh.yaml (and its products/, so shared-key references resolve) into a
   temporary folder, adds this contract as products/<team.name>/<name>.odcs.yaml and runs the registry's own
   tools/validate_registry.py (ODCS v3.2.0 schema, R2 file and folder names, GP-3/4/5/6/7). The registry is the judge:
   when the governance pair adds a rule there, this check follows. The template's CI clones your mesh registry; locally
   the skeleton of the kit works too (`--registry ../mesh-registry-skeleton`: skeleton mode, mesh checks skipped).
2. With --duckdb: every schema object of the contract exists as a table, has exactly the contract's columns, with a
   DuckDB type that matches the logicalType, and required columns have no NULL.
3. With --duckdb: every `sql` quality rule (mustBe / mustBeLessThan / mustBeGreaterThan / mustBeLessOrEqualTo /
   mustBeGreaterOrEqualTo) is run on the DuckDB table. A query that cannot run is a FAIL line; the next rules still run.
The table checks (2 and 3) are skipped while the registry CI fails: fix its ERROR lines first.
Exit 0 = OK, 1 = a check failed. Needs: pyyaml, jsonschema (registry), duckdb (--duckdb).
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent.parent
TYPES = {   # logicalType -> DuckDB types accepted for it
    "string": {"VARCHAR"},
    "integer": {"BIGINT", "INTEGER", "SMALLINT", "TINYINT", "HUGEINT", "UBIGINT", "UINTEGER"},
    "number": {"DOUBLE", "FLOAT", "REAL"},          # DECIMAL(p,s) accepted below
    "boolean": {"BOOLEAN"},
    "date": {"DATE"},
    "timestamp": {"TIMESTAMP", "TIMESTAMP WITH TIME ZONE"},
}
BOUNDS = {"mustBe": lambda v, b: v == b, "mustBeLessThan": lambda v, b: v < b, "mustBeGreaterThan": lambda v, b: v > b,
          "mustBeLessOrEqualTo": lambda v, b: v <= b, "mustBeGreaterOrEqualTo": lambda v, b: v >= b}


def team_name(contract: dict) -> str | None:
    """team.name, or None when `team` is not a block with a name (the registry CI then says what to write)."""
    team = contract.get("team")
    name = team.get("name") if isinstance(team, dict) else None
    return name if isinstance(name, str) and name else None


def registry_check(contract_path: Path, contract: dict, owner: str, registry: Path) -> bool:
    validator = registry / "tools" / "validate_registry.py"
    if not validator.exists():
        print(f"FAIL registry: {validator} not found (clone your mesh registry, or pass --registry)")
        return False
    with tempfile.TemporaryDirectory(prefix="contract-check-") as tmp:
        t = Path(tmp)
        shutil.copytree(registry / "tools", t / "tools")
        for d in ("products", "access", "decisions", "councils"):
            src = registry / d
            shutil.copytree(src, t / d) if src.exists() else (t / d).mkdir()
        if (registry / "mesh.yaml").exists():
            shutil.copy(registry / "mesh.yaml", t / "mesh.yaml")
        name = contract.get("name")
        file_name = contract_path.name if not contract or isinstance(name, (list, dict)) else f"{name}.odcs.yaml"
        dest = t / "products" / (team_name(contract) or owner) / file_name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(contract_path, dest)        # replaces the registry's copy of this contract if it is already there
        r = subprocess.run([sys.executable, str(t / "tools" / "validate_registry.py")], capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip()
        print("registry CI:", out.replace("\n", "\n    "))
        return r.returncode == 0


def table_check(contract: dict, db: Path) -> bool:
    import duckdb
    ok = True
    con = duckdb.connect(str(db), read_only=True)
    for obj in contract.get("schema") or []:
        table = obj.get("physicalName") or obj["name"]
        cols = {r[0]: r[1].upper() for r in con.execute(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? ORDER BY ordinal_position",
            [table]).fetchall()}
        if not cols:
            print(f"FAIL {table}: table not found in {db} (run dbt build first)")
            ok = False
            continue
        props = obj.get("properties") or []
        expected = [p["name"] for p in props]
        if set(cols) != set(expected):
            print(f"FAIL {table}: columns {sorted(cols)} != contract {sorted(expected)} (missing: "
                  f"{sorted(set(expected) - set(cols))}, extra: {sorted(set(cols) - set(expected))})")
            ok = False
        for p in props:
            got, lt = cols.get(p["name"]), str(p.get("logicalType", "")).lower()
            if got and lt in TYPES and got not in TYPES[lt] and not (lt == "number" and got.startswith("DECIMAL")):
                print(f"FAIL {table}.{p['name']}: DuckDB type {got} does not match logicalType {lt}")
                ok = False
            if got and p.get("required"):
                n = con.execute(f'SELECT COUNT(*) FROM "{table}" WHERE "{p["name"]}" IS NULL').fetchone()[0]
                if n:
                    print(f"FAIL {table}.{p['name']}: required but {n} NULL value(s)")
                    ok = False
        rules = [(None, r) for r in obj.get("quality") or []] + [(p["name"], r) for p in props for r in p.get("quality") or []]
        for col, r in rules:
            if r.get("type") != "sql":
                continue
            bound = next(((k, r[k]) for k in BOUNDS if k in r), None)
            if bound is None:
                print(f"SKIP {table}: rule {r.get('description')!r} has no mustBe... bound")
                continue
            label = f"{table}{'.' + col if col else ''}: {r.get('description')}"
            if not str(r.get("query") or "").strip():
                print(f"FAIL {label}: no `query:` line, write the SQL that returns the number to compare")
                ok = False
                continue
            try:
                result = con.execute(str(r["query"]))       # None when the query is only a comment
                row = result.fetchone() if result is not None else None
            except duckdb.Error as e:
                print(f"FAIL {label}: the query cannot run: {str(e).strip().splitlines()[0]}")
                ok = False
                continue
            v = row[0] if row else None
            try:
                good = BOUNDS[bound[0]](v, bound[1])
            except TypeError:                   # no row, NULL or text: nothing to compare with the bound
                good = False
            print(f"{'PASS' if good else 'FAIL'} {label} (got {v}, {bound[0]} {bound[1]})")
            ok &= good
    con.close()
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--contract", default=None, help="default: the output_port.contract of product.yaml")
    ap.add_argument("--registry", type=Path, required=True, help="your mesh registry (cloned), or the kit's skeleton")
    ap.add_argument("--duckdb", type=Path, help="DuckDB file built by dbt (profiles.yml: product.duckdb)")
    a = ap.parse_args()
    product = yaml.safe_load((HERE / "product.yaml").read_text(encoding="utf-8"))
    path = Path(a.contract) if a.contract else HERE / product["output_port"]["contract"]
    owner = str(product.get("owner") or "unknown")
    try:
        contract = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:                      # the registry CI names the line and says what to do
        registry_check(path, {}, owner, a.registry.resolve())
        print("CONTRACT FAILED")
        return 1
    if not isinstance(contract, dict):
        found = "an empty file" if contract is None else "a list" if isinstance(contract, list) else "plain text"
        print(f"FAIL {path.name}: the contract must be a block of `key: value` lines (apiVersion:, kind:, name:, ...), "
              f"found {found}")
        print("CONTRACT FAILED")
        return 1
    ok = True
    if contract.get("name") != product.get("product"):
        print(f"FAIL product.yaml: product {product.get('product')!r} != contract name {contract.get('name')!r}")
        ok = False
    team = team_name(contract)
    if team and team != product.get("owner"):   # no team name at all: the registry CI reports it (R1 or R2)
        print(f"FAIL product.yaml: owner {product.get('owner')!r} != contract team.name {team!r}")
        ok = False
    registry_ok = registry_check(path, contract, owner, a.registry.resolve())
    ok &= registry_ok
    if a.duckdb and registry_ok:
        ok &= table_check(contract, a.duckdb)
    elif a.duckdb:
        print("SKIP table checks: fix the registry CI errors first")
    print("CONTRACT OK" if ok else "CONTRACT FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
