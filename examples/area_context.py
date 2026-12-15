"""Use one Information representation to describe area and resolve its inputs."""

import json

from motif.core import Information, assess_requirement


AREA = Information.cue(r"""
{
    inputs: {
        dimensions: {width: int & >0, height: int & >0}
        unit: "cm"
    }
    effects: []
    output: {
        value: int & >0
        unit: "\(inputs.unit)²"
    }
}
""")


def area(*, width: int, height: int) -> int:
    """Multiply the dimensions of a rectangle in the same unit."""
    return width * height


def context(motif: Information, *, consumer: Information) -> Information:
    """Compose a known measurement for this example's request and consumer."""
    sources = Information(width="sample rectangle measurement 1")
    observation = Information(
        inputs={"dimensions": {"width": 4}, "unit": "cm"},
        sources=sources,
    )
    relevant = {
        "calculate area": observation,
        "inspect sources": Information(sources=sources),
    }
    return (
        motif
        & Information(subject="sample rectangle", consumer=consumer)
        & relevant[consumer["purpose"].export()]
    )


def main() -> None:
    need = Information(subject="sample rectangle") & AREA
    before = context(need, consumer=Information(purpose="calculate area"))
    inspection = context(need, consumer=Information(purpose="inspect sources"))
    partial = {
        "width": before["inputs.dimensions.width"].export(),
        "height_known": before["inputs.dimensions.height"].determined() is True,
        "area_known": before["output.value"].determined() is True,
        "output_unit": before["output.unit"].export(),
        "effects": before["effects"].export(),
        "sources": before["sources"].export(),
    }
    assert partial["width"] == 4 and partial["output_unit"] == "cm²"
    assert not partial["height_known"] and not partial["area_known"]
    assert inspection["inputs.dimensions.width"].determined() is not True
    assert inspection["sources"].export() == partial["sources"]

    ready = before & Information(
        inputs={"dimensions": {"height": 3}},
        sources={"height": "sample rectangle measurement 2"},
    )
    value = area(**ready["inputs.dimensions"].export())
    observed = Information(output={"value": value})
    outcome, _ = assess_requirement(observed["output.value"], ready["output.value"])
    assert outcome == "admissible"
    completed = ready & observed & Information(sources={"area": "area invocation"})
    assert completed["output.value"].export() == 12
    print(json.dumps(
        {
            "source_inspection": inspection["sources"].export(),
            "before_execution": partial,
            "after_execution": completed.export(),
        },
        indent=2, ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
