# Writing with Motif

Start with the Python operation that solves the domain problem. Add
Motif when the application needs to bind values later, describe an
operation before running it, check a contract, or record an invocation.

## Follow a partial review

From a Motif checkout, make the evaluator available and run the example.

```sh
uv run --locked python -m motif evaluator check
uv run --locked python -m examples.progressive_resolution
uv run --locked python -m examples.progressive_resolution --title "Corridor review"
```

The example progressively resolves one corridor review.

| Step | What becomes known |
| --- | --- |
| Constrain the review with CUE `Information` | Supply the voltage threshold and leave the title open. |
| Observe the source and register its value | Record the source name and digest. Use `ref` and `bind` to connect the records to the Python screen. |
| Ask `Runtime.predict` | The transformation carries the source and the threshold. The number of matching rows is still unknown. |
| Run the independent screen | Python returns the identifiers, `Result` supplies the observed count, and the runtime records the invocation. The title can stay absent. |
| Add the title when supplied | Unify it with the review. The screening result and its provenance remain intact. |

A CUE default picks an admissible value at export. Evidence comes from
an actual observation or execution. For a revised CSV, run the screen
against the new source and retain both digests if comparing the two
results. Each digest identifies the bytes observed in its own run.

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

When you add an operation that changes state, declare its effect in the
registry and let the application's policy decide whether to invoke it.
For presentation and identity, start with the
[presentation guide](presentation.md). The
[core reference](core.md) documents strict membership and the runtime's
recording and authorization hooks.
