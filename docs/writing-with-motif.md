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

On the same release, select the two delay readings for each project to
see what needs a docket review. The readings for P04 differ by a month.
The screening outcome establishes which projects enter the review.
The docket and the reviewer's judgment establish what the readings support.

The Data page binds the selected release to Fieldbook's existing query
operation. **Run query** supplies the SQL and presents the table it
returns. Selecting P04 in Review uses the project identifier from the
result to find the source excerpt. This is an application composition
over release references, computation and interaction.

When you add an operation that changes state, declare its effect in the
registry and let the application's policy decide whether to invoke it.
For presentation and identity, start with the
[presentation guide](presentation.md). The
[core reference](core.md) documents strict membership and the runtime's
recording and authorization hooks.
