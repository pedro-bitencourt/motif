"""Determine the shape of a transpose before its matrix arrives."""

import json

from motif.core import Information, assess_requirement


Matrix = tuple[tuple[int, ...], ...]


def transpose(matrix: Matrix) -> Matrix:
    """Transpose a rectangular matrix of positive dimensions."""
    return tuple(zip(*matrix, strict=True))


def transposed_shape(shape: Information) -> Information:
    """Relate dimensions without requiring any matrix elements."""
    return Information.cue(
        "{rows: source.columns, columns: source.rows}", source=shape,
    )


def shape_of(matrix: Matrix) -> Information:
    """Read dimensions from a rectangular matrix of positive dimensions."""
    return Information(rows=len(matrix), columns=len(matrix[0]))


def main() -> None:
    input_shape = Information.cue("{rows: int & >0, columns: 3}")
    output_shape = transposed_shape(input_shape)
    before = {
        "rows": output_shape["rows"].export(),
        "columns_known": output_shape["columns"].determined() is True,
    }

    matrix = ((12, 19, 14), (27, 31, 29))
    resolved_input = input_shape & shape_of(matrix)
    result = transpose(matrix)
    observed_output = shape_of(result)
    status, conflicts = assess_requirement(observed_output, transposed_shape(resolved_input))
    if status != "admissible":
        raise ValueError("; ".join(conflicts) or "The observed transpose shape is unresolved.")
    print(json.dumps({
        "before_matrix": before,
        "after_matrix": observed_output.export(),
        "transpose": result,
    }, indent=2))


if __name__ == "__main__":
    main()
