"""Resolve a corridor review as its inputs and review title become known."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from motif.core import Information, Registry, Result, Runtime, bind, preserve, ref


REVIEW = Information.cue("""{
    minimum_kv: int & >=0
    title: string
}""")

DEMO = """project_id,voltage_kv
P01,345
P02,500
P03,230
"""


def describe_screen(
    inputs: dict[str, Information], arguments: dict,
) -> Information:
    return preserve(inputs["projects"], "source", "digest") & {
        "minimum_kv": arguments["minimum_kv"],
    }


def screen_projects(
    projects: tuple[tuple[str, int], ...], minimum_kv: int,
) -> Result:
    """Screen project identifiers by the threshold used by the consumer."""
    selected = tuple(
        project for project, voltage in projects if voltage >= minimum_kv
    )
    return Result(selected, Information(rows=len(selected)))


def review(corridors: Path | None, minimum_kv: int, title: str | None) -> dict:
    """Observe the source, run the independent screen, and refine the review."""
    pattern = REVIEW & {"minimum_kv": minimum_kv}
    source = corridors.read_bytes() if corridors else DEMO.encode()
    projects = tuple(
        (record["project_id"], int(record["voltage_kv"]))
        for record in csv.DictReader(source.decode().splitlines(keepends=True))
    )
    observation = Information(
        source=corridors.name if corridors else "bundled example",
        digest=hashlib.sha256(source).hexdigest(),
    )
    registry = Registry("corridors")
    registry.register("projects", projects, information=observation)
    registry.register(
        "screen", screen_projects, effects=(), transform=describe_screen,
    )
    composition = bind(
        screen_projects, projects=ref(registry, "projects"),
        minimum_kv=pattern["minimum_kv"].export(),
    )
    records: list = []
    runtime = Runtime(registry, record=records.append)
    prediction = runtime.predict(composition)[composition]
    selected, acquired = runtime.run(composition)
    resolved = pattern & acquired
    if title is not None:
        resolved &= {"title": title}
    return {
        "known_before_run": prediction.export(),
        "title_known_before_run": pattern["title"].determined() is True,
        "selected": list(selected),
        "observed_rows": resolved["rows"].export(),
        "recorded_operation": records[0].steps[0][0],
        "title": resolved["title"].export() if title is not None else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corridors", type=Path)
    parser.add_argument("--minimum-kv", type=int, default=345)
    parser.add_argument("--title", help="Review title supplied after screening")
    arguments = parser.parse_args()
    print(json.dumps(review(
        arguments.corridors, arguments.minimum_kv, arguments.title,
    ), indent=2))


if __name__ == "__main__":
    main()
