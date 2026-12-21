#!/usr/bin/env python3
"""Mock data from an ODCS v3.2.0 contract (Data Mesh project, milestone M1 "contract first", fallback D7).

At M1 every producer publishes its contract AND a mock output port that follows it, so consumers can build
against the contract before the real product exists. This script writes that mock: one file per schema object,
with the columns, types, required fields and primary keys of the contract. Domain-neutral: it reads only the
contract, never a dataset.

    python mock_from_contract.py <contract>.odcs.yaml                      # 200 rows per object, CSV in ./mock/
    python mock_from_contract.py <contract>.odcs.yaml --rows 50 --format parquet --out mock/   # parquet needs duckdb
    python mock_from_contract.py <contract>.odcs.yaml --check              # re-reads the files and checks them

Rules used to fill a column (all deterministic, --seed changes the values):
  - `examples` of the property, or its `enum` values, are cycled when present (best way to get realistic values:
    add `examples: [...]` to your contract);
  - `logicalTypeOptions` `minimum` / `maximum` bound integer and number columns (default 0..100);
  - `logicalType` string / integer / number / boolean / date / timestamp (hourly from 2027-01-25T00:00Z) / time /
    object / array (JSON text);
  - primary-key columns (and `unique: true` columns) are unique; their combination is unique for composite keys;
  - `required: true` columns are never empty; optional ones are empty in about 10% of the rows.
The mock is NOT checked against the contract's `quality` SQL rules (they are written for the real warehouse):
run them on your real output port. Needs: pyyaml (and duckdb for --format parquet).
"""
import argparse, csv, datetime as dt, json, math, random, sys
from pathlib import Path

import yaml

BASE_TS = dt.datetime(2027, 1, 25, tzinfo=dt.timezone.utc)


def key_columns(props):
    pk = sorted((p for p in props if p.get("primaryKey")), key=lambda p: p.get("primaryKeyPosition", 0))
    return [p["name"] for p in pk]


def value(p, k, rng):
    """k-th distinct value of property p (k >= 0)."""
    pool = p.get("examples") or p.get("enum")
    lt = str(p.get("logicalType", "string")).lower()
    opts = p.get("logicalTypeOptions") or {}
    if pool and not p.get("_unique_needed"):
        return pool[k % len(pool)]
    if lt == "integer":
        lo, hi = int(opts.get("minimum", 0)), int(opts.get("maximum", 100))
        return lo + k if p.get("_unique_needed") else rng.randint(lo, hi)
    if lt == "number":
        lo, hi = float(opts.get("minimum", 0)), float(opts.get("maximum", 100))
        return round(lo + k * 0.5, 3) if p.get("_unique_needed") else round(rng.uniform(lo, hi), 3)
    if lt == "boolean":
        return k % 2 == 0 if p.get("_unique_needed") else rng.random() < 0.5
    if lt == "date":
        return (BASE_TS + dt.timedelta(days=k)).date().isoformat()
    if lt == "timestamp":
        return (BASE_TS + dt.timedelta(hours=k)).isoformat().replace("+00:00", "Z")
    if lt == "time":
        return f"{k % 24:02d}:{(k * 7) % 60:02d}:00"
    if lt in ("object", "array"):
        return json.dumps({"mock": k} if lt == "object" else [k])
    if pool:                                           # unique string column with examples: suffix them
        return f"{pool[k % len(pool)]}_{k // len(pool)}" if k >= len(pool) else pool[k]
    return f"{p['name']}_{k:04d}"


def rows_for(obj, n, rng):
    props = obj.get("properties") or []
    pk = key_columns(props)
    for p in props:
        p["_unique_needed"] = p["name"] in pk or bool(p.get("unique"))
    # composite key: mixed radix, so every row has a distinct combination (station x hour, zone x day ...)
    radix = max(1, math.ceil(n ** (1 / len(pk)))) if pk else 1
    out = []
    for i in range(n):
        row, rest = {}, i
        for p in props:
            name = p["name"]
            if name in pk:
                if pk.index(name) == len(pk) - 1:
                    k = rest
                else:
                    k, rest = rest % radix, rest // radix
                row[name] = value(p, k, rng)
            elif p.get("unique"):
                row[name] = value(p, i, rng)
            elif not p.get("required") and rng.random() < 0.1:
                row[name] = None
            else:
                row[name] = value(p, rng.randrange(10_000), rng)
        out.append(row)
    for p in props:
        p.pop("_unique_needed", None)
    return out


def write(obj_name, rows, cols, out, fmt):
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{obj_name}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows([{c: ("" if r[c] is None else r[c]) for c in cols} for r in rows])
    if fmt == "parquet":
        import duckdb                                  # only needed for parquet
        pq = out / f"{obj_name}.parquet"
        duckdb.sql(f"COPY (SELECT * FROM read_csv_auto('{path}', header=true)) TO '{pq}' (FORMAT parquet)")
        path.unlink()
        path = pq
    return path


def check(obj, path):
    """Re-read a CSV mock and check columns, required fields and key uniqueness. Returns a list of errors."""
    props = obj.get("properties") or []
    with path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    errs = []
    cols = [p["name"] for p in props]
    if rows and list(rows[0].keys()) != cols:
        errs.append(f"{path.name}: columns {list(rows[0].keys())} != contract {cols}")
    for p in props:
        if p.get("required") and any(r[p["name"]] == "" for r in rows):
            errs.append(f"{path.name}: required column {p['name']} has empty values")
        if p.get("unique") and len({r[p['name']] for r in rows}) != len(rows):
            errs.append(f"{path.name}: unique column {p['name']} has duplicates")
    pk = key_columns(props)
    if pk and len({tuple(r[c] for c in pk) for r in rows}) != len(rows):
        errs.append(f"{path.name}: primary key {pk} has duplicates")
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("contract")
    ap.add_argument("--rows", type=int, default=200)
    ap.add_argument("--out", default="mock")
    ap.add_argument("--format", choices=["csv", "parquet"], default="csv")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--check", action="store_true", help="re-read the CSV files and check them against the contract")
    a = ap.parse_args()
    contract = yaml.safe_load(Path(a.contract).read_text(encoding="utf-8")) or {}
    objs = contract.get("schema") or []
    if not objs:
        print("ERROR the contract has no schema objects: nothing to mock")
        return 1
    rng, errs = random.Random(a.seed), []
    for obj in objs:
        name = obj.get("physicalName") or obj["name"]
        rows = rows_for(obj, a.rows, rng)
        path = write(name, rows, [p["name"] for p in obj.get("properties") or []], Path(a.out), a.format)
        print(f"{path}: {len(rows)} rows")
        if a.check and a.format == "csv":
            errs += check(obj, path)
    for e in errs:
        print("ERROR", e)
    if a.check:
        print("CHECK OK" if not errs else f"CHECK: {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
