"""Resolve a corridor review as its inputs and review title become known."""

import argparse
import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from motif.core import Information, Registry, Runtime, bind, preserve, ref


REVIEW = Information.cue("""{
    minimum_kv: int & >=0
    title: string
}""")

DEMO = """project_id,voltage_kv
P01,345
P02,500
P03,230
"""


@dataclass(frozen=True)
class Project:
    project_id: str
    voltage_kv: int


def screen_projects(
    projects: tuple[Project, ...], minimum_kv: int,
) -> tuple[Project, ...]:
    """Keep the projects that meet the review's voltage threshold."""
    return tuple(project for project in projects if project.voltage_kv >= minimum_kv)


def review(corridors: Path | None, minimum_kv: int, title: str | None) -> dict:
    """Observe the source, run the independent screen, and refine the review."""
    pattern = REVIEW & {"minimum_kv": minimum_kv}
    screen = bind(screen_projects, minimum_kv=pattern["minimum_kv"].export())

    source = corridors.read_bytes() if corridors else DEMO.encode()
    projects = tuple(
        Project(project_id=record["project_id"], voltage_kv=int(record["voltage_kv"]))
        for record in csv.DictReader(source.decode().splitlines(keepends=True))
    )
    observation = Information(
        source=corridors.name if corridors else "bundled example",
        digest=hashlib.sha256(source).hexdigest(),
    )
    registry = Registry("corridors")
    registry.register("projects", projects, information=observation)
    registry.register(
        "screen", screen_projects, effects=(), subject="projects",
        preserves=("source", "digest"),
    )
    composition = bind(screen, projects=ref(registry, "projects"))
    records: list = []
    runtime = Runtime(registry, record=records.append)
    prediction = runtime.predict(composition)[composition]
    selected, acquired = runtime.run(composition)
    resolved = pattern & acquired & Information(
        selected_projects=selected, rows=len(selected),
    )
    if title is not None:
        resolved &= {"title": title}
    return {
        "known_before_run": preserve(
            pattern & prediction, "minimum_kv", "source", "digest",
        ).export(),
        "title_known_before_run": pattern["title"].determined() is True,
        "selected_projects": resolved["selected_projects"].export(),
        "selected": [project.project_id for project in selected],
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
