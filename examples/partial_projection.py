"""Resolve a table projection from its CSV header before loading its rows."""

import argparse
import csv
import json
from io import StringIO
from pathlib import Path
from typing import TextIO

import pandas as pd

from examples.progressive_resolution import DEMO
from motif.core import Information, assess_requirement, preserve


def projected_shape(source: Information, variables: tuple[str, ...]) -> Information:
    """A projection preserves row count and takes its ordered columns from the request."""
    return Information.cue("""{
        rows: source.rows
        columns: wanted
        width: len(columns)
    }""", source=source, wanted=variables)


def describe(stream: TextIO, variables: tuple[str, ...]) -> tuple[Information, Information]:
    """Observe the header of an ordinary CSV with unique, named columns."""
    header = next(csv.reader(stream), [])
    if not header or "" in header or len(header) != len(set(header)):
        raise ValueError("Expected a CSV header with unique, non-empty column names.")
    source = Information.cue("{rows: int & >=0}") & {"columns": header}
    requirement = Information.cue("{columns: [...or(available)]}", available=source["columns"])
    return projected_shape(source, variables), requirement


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--describe-only", action="store_true")
    parser.add_argument("columns", nargs="*", default=["project_id", "voltage_kv"])
    arguments = parser.parse_args()

    source = arguments.csv
    stream = source.open(encoding="utf-8-sig", newline="") if source else StringIO(DEMO)
    with stream:
        try:
            plan, requirement = describe(stream, tuple(arguments.columns))
        except ValueError as error:
            parser.error(str(error))
        status, conflicts = assess_requirement(plan, requirement)
        if status != "admissible":
            parser.error("\n".join(conflicts) or "The requested columns are unresolved.")
        report = {
            "before_rows": preserve(plan, "columns", "width").export(),
            "row_count_known": plan["rows"].determined() is True,
        }
        if not arguments.describe_only:
            stream.seek(0)
            result = pd.read_csv(stream)[arguments.columns]
            rows, width = result.shape
            observed = Information(rows=rows, width=width, columns=list(result.columns))
            report["after_rows"] = (plan & observed).export()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
