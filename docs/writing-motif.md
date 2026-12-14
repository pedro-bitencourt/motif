# Writing Motif

Motif development makes information, native computation and governed
realization easier to compose. The [core reference](core.md) defines the
existing contracts. The [development guide](development.md) covers
checks and release authority.

The [corridor review](../examples/progressive_resolution.py) provides a
small boundary to inspect. The comparison starts with what the consumer
needs and identifies which mechanism already provides it.

| Consumer need | Existing mechanism |
| --- | --- |
| Apply a voltage threshold to project records | Keep the selection loop in an ordinary Python function. The function can be called independently. |
| Describe the screen before it runs | Register an information transformation for the function. It carries the source observation and derives the known threshold. |
| Keep another part of the review open | Represent the incomplete review as `Information`. Bind the inputs of the independent screen and leave the title unresolved. |
| Preserve what happened | Use the observed source digest and the runtime record. The screen supplies its row count when it runs. |
| Decide whether to run an effectful operation | Declare effects at registration. The application policy answers at invocation time. |

Keep authoritative facts with the value or relationship they describe.
Derive meaning from signatures, observations and existing declarations
when the source supports it. Use composition to connect these facts
instead of carrying a second input schema or source record.

Before extracting a mechanism, identify independent consumers that
need the same operation and show how their code becomes simpler.
The example uses the existing registry, CUE information and runtime.
The placement of selection and judgment, and any common resolver API,
remain open. Application policy continues to own authorization.

To try the example and follow it into a Fieldbook workspace, see
[Writing with Motif](writing-with-motif.md).
