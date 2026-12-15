# Writing with Motif

Start with the Python operation that solves the domain problem. Add
Motif when the application needs to bind values later, describe an
operation before running it, check a contract, or record an invocation.

## Resolve a corridor review

From a Motif checkout, make the evaluator available and run the example.

```sh
uv run --locked python -m motif evaluator check
uv run --locked python -m examples.progressive_resolution
uv run --locked python -m examples.progressive_resolution --title "Corridor review"
```

In [the corridor review](../examples/progressive_resolution.py),
`screen_projects` is a regular Python function. Call it directly when
the records and threshold are already available. The example adds Motif
to preserve where the records came from and carry the review forward
while the title remains open.

1. Refine the CUE review pattern with the threshold and bind it to the
   screen. The computation can wait for its `projects` argument.
2. Observe the CSV bytes. Parse them into named `Project` values and
   register the values with the source name and digest. Bind `projects`
   to a reference to that entry.
3. Read `known_before_run`. The threshold comes from the review pattern.
   `Runtime.predict` describes which source information the screen will
   carry through. The selected projects and their count are still open.
4. Run the screen. Unify its acquired provenance and the selected
   projects with the review pattern. Derive the count with
   `len(selected)`. Project the identifiers separately for comparison
   with Fieldbook.
5. Unify a supplied title with the same review. Run both commands and
   compare their selected projects, count and digest. These agree whether
   the title arrives or stays open.

A CUE default picks an admissible value at export. Evidence comes from
an actual observation or execution. For a revised CSV, run the screen
against the new source and retain both digests if comparing the two
results. Each digest identifies the bytes observed in its own run.

## Derive a shape before transposing

```sh
uv run --locked python -m examples.partial_transpose
```

[Partial transpose](../examples/partial_transpose.py) starts with a
rectangular matrix known to have three columns and a positive but
unspecified row count. The relationship
`{rows: source.columns, columns: source.rows}` gives its transpose
three rows immediately. Its column count stays open, so read the known
row field and use `determined()` to check the column field before
exporting it.

When the two-by-three matrix arrives, unify its observed dimensions
with the input pattern and derive the now-complete output shape. Run
the Python transpose and unify its measured shape with that
description. The example prints three rows and two columns along with
the values. The relation can be used on its own whenever a caller
only needs the dimensions.

### Plan a projection from the header

Fieldbook's `columns` instrument checks each requested name against
`data.columns` and returns the columns in the requested order. Use that
ordinary operation when the frame is available. When only a CSV header
is available, you can already prepare the output columns and reject a
misspelling before parsing any rows.

```sh
uv run --locked python -m examples.partial_projection --describe-only voltage_kv project_id
uv run --locked python -m examples.partial_projection voltage_kv project_id
```

The [example](../examples/partial_projection.py) reads a CSV with unique,
non-empty header names. CUE unifies the requested list with a list whose
elements must be known column names. This gives two columns in the
requested order and leaves the row count open. Try `voltage_kv missing`
to see the rejected request. The second command loads the bundled rows,
runs the pandas projection and checks its actual shape against the
earlier description. Pass `--csv` with the shipped Fieldbook fixture
path below to use its header and data.

### Assess a requirement as evidence arrives

Keep evidence and the requirement independently available for later
comparison. For a review that requires an exact published release:

```python
from motif.core import Information, assess_requirement

draft = Information(release=str)
required = {"release": "corridors.high_voltage@v1"}
status, conflicts = assess_requirement(draft, required)
assert status == "unresolved"

selected = draft & {"release": "corridors.high_voltage@v1"}
status, conflicts = assess_requirement(selected, required)
assert status == "admissible"
```

An observed release of `corridors.projects@v1` gives `conflicting`
and reports the release field. A default can supply an admissible
choice at export while this check still awaits evidence. When the
assessment is admissible, the application still supplies and enforces
the authority for the actual operation. For the query below,
Fieldbook checks `READ` in its own runtime.

## Apply the boundary in Fieldbook

The shipped Fieldbook corridor workspace registers a high-voltage view
over its project table. Run the Motif example on that same input.

```sh
uv run --locked python -m examples.progressive_resolution \
  --corridors /path/to/Fieldbook/examples/corridors/sources/projects.csv
```

Compare the screen with Fieldbook on a fresh copy of the example workspace.
Build `projects` and `high_voltage` from the same CSV you gave Motif.
In Fieldbook's Data view, select the published high-voltage release and run
`SELECT project_id FROM data ORDER BY project_id` in Explore. It should
return the same six project identifiers as the Motif screen at 345 kV.
Record the Fieldbook release alongside the CSV digest from Motif so you
can identify the two inputs when repeating the comparison.

### Carry a query result into the review

Run this from the Fieldbook checkout with its Motif evaluator available.
Set `corridor_workspace` to the disposable workspace you built above.
The query finds disagreements between two available readings.

```sh
corridor_workspace=/path/to/copied/corridors
uv run --locked python - "$corridor_workspace" <<'PY'
import sys
from pathlib import Path

from fieldbook.runtime import Reference, Runtime, bind, operations
from motif.core import Information

release = Reference.parse("corridors.high_voltage@v1")
sql = """
    SELECT project_id, delay_months, second_reading_months
    FROM data
    WHERE delay_months <> second_reading_months
    ORDER BY project_id
"""
with Runtime() as runtime:
    workspace = runtime.open_workspace(Path(sys.argv[1]))
    query = bind(operations.query, workspace=workspace, release=release, sql=sql)
    readings = runtime.run(query, workspace).value

review = Information.cue("{title: string, disagreements: int & >=0}") & {
    "release": str(release),
    "disagreements": len(readings),
}
print(f"{review['disagreements'].export()} disagreement in {review['release'].export()}")
print(readings.to_string(index=False))
PY
```

The fixture reports one disagreement, with readings of 27 and 26 months
for P04. The count comes from the returned table and the title remains
open. The Data page's **Run query** calls the same operation and supplies
the workspace for you. Use P04 in Review to locate the docket excerpt and
judge what the source supports.

Binding the published release reuses Fieldbook's 345 kV restriction.
The review query only needs SQL for the question about the readings.
Fieldbook owns the restriction, codebook, release identity, authorization
and run record. Motif combines the observed count and its release with
the unfinished review. Judgment about the readings belongs to the
reviewer in Fieldbook.

When you add an operation that changes state, declare its effect in the
registry and let the application's policy decide whether to invoke it.
For presentation and identity, start with the
[presentation guide](presentation.md). The
[core reference](core.md) documents strict membership and the runtime's
recording and authorization hooks.
