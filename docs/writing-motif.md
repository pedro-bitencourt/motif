# Writing Motif

Start with a consumer's operation and ask which information it can use
before execution, which it gains afterward, and who can authorize the
invocation. Run the [corridor review](../examples/progressive_resolution.py),
[partial transpose](../examples/partial_transpose.py) and
[partial projection](../examples/partial_projection.py) to compare the
information each operation needs.

## Write a semantic signature

Before choosing parameters, name the relationship, the information it
transforms, and the entities essential to its meaning. Area relates a
rectangle's width and height to a number. Context relates an informational
need to its intended consumer. Record an essential dependency even when
the surrounding context can supply it. Keep the Context consumer explicit
as `context(motif, *, consumer)`. The same need can yield different
relevant information for different consumers.

Use `Information` for a value and for a description of ordinary Python
functionality. An operation's description can state its required inputs,
effects and result information. Python keeps its ordinary signature and
computes the value when the caller supplies the inputs.

Run the [area and context example](../examples/area_context.py) with
`uv run --locked python -m examples.area_context`. The scoped context
supplies a recorded width and its source for the area consumer, and
only the source observation for the provenance inspection. Before
execution, the caller knows the result unit and that the operation declares
no effects. The height and numerical area remain open. A second
observation supplies the height. The caller gives both dimensions to
`area` and records the returned number as execution evidence alongside
the two independent measurements. The example supplies context from a
fixed fixture. In an application, the intended consumer informs relevance
and the application's authority still governs reads and delivery.

## Keep the function about its input and output

The corridor screen takes project records and a voltage threshold. It
returns the selected records, so a later step can inspect their voltages,
project their identifiers, or count them.

```python
return tuple(project for project in projects if project.voltage_kv >= minimum_kv)
```

The earlier version returned identifiers and attached `rows` with
`Result`. Returning projects preserves values for the next consumer.
At the review boundary, `len(selected)` derives the count from the same
collection that supplies the identifiers. Use `Result` when a function
has information that a caller cannot recover from its returned value,
such as a solver's termination reason.

## Compare the machinery at the boundary

| Consumer need | Existing machinery and what the caller supplies |
| --- | --- |
| Select matching projects now | Call `screen_projects(projects, minimum_kv)`. Python needs the two arguments. |
| Choose the threshold before finding the source | Use `bind` twice. The application decides where the source comes from and when to supply it. |
| Reuse a named source with provenance and record the invocation | Register the source value and its observation. Register the screen with its effects and its preservation rule. Compose with `ref` and run with a record hook. |
| Derive transpose dimensions while the matrix is absent | Call `transposed_shape` on CUE information. It takes the input dimensions as information. Native transposition takes the matrix when it arrives. |
| Check a table projection while rows are absent | Pass the available and requested columns to the [projection's information relation](../examples/partial_projection.py). Ask CUE about the known shape before loading the data. |

The screen registration uses `subject="projects"` and
`preserves=("source", "digest")`. The earlier version supplied a
transformation callback for this projection and the threshold. The
threshold already belongs to the review pattern, so its value is
available before the call. The preservation declaration describes the
relationship between source and result, and the application unifies its
threshold with the predicted or acquired information at the review
boundary.

The transpose relation needs both dimension names to express its
mapping. One CUE expression describes that mapping when either dimension
is still open. The same function derives the completed output shape after
the input shape is observed. The native transpose runs separately.

The projection also checks the request against the observed header.
The CUE list constraint checks each requested name while preserving the
requested order. The projected width comes from that list. The row
count stays open because the header carries no count. Keep the normal
value-side column check when the operation runs on a frame.

Both examples use `assess_requirement` to check an information
requirement. The projection checks the proposed columns against the
header before reading rows. The transpose checks its measured result
against the expected shape. In each case native CUE supplies the rule
and the conflicting field messages. The caller decides how to show
the outcome or whether to proceed.

The caller still chooses which independent work to run, when facts arrive,
and which record or source observation belongs to a review. These
examples leave those choices visible in ordinary code. Consider an
extraction when another consumer repeats the same decisions or
translation. The examples use the existing Core API.

The [core reference](core.md) defines the contracts. The
[development guide](development.md) covers checks and release authority.
For commands and the Fieldbook walkthrough, see
[Writing with Motif](writing-with-motif.md).
