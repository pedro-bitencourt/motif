"""Resolve glyph roles before a renderer realizes them."""

import json

from motif.core import Information


GLYPHS = {
    "open": "circle-dashed",
    "partial": "circle-dot-dashed",
    "complete": "target",
    "checked": "circle-check",
    "unknown": "circle-help",
    "problem": "triangle-alert",
}

ROLES = {
    "objective.unspecified": {"glyph": "open", "label": "Unspecified", "tone": "muted"},
    "objective.partial": {"glyph": "partial", "label": "Partly specified", "tone": "accent"},
    "objective.specified": {"glyph": "complete", "label": "Specified", "tone": "ink"},
    "objective.achieved": {"glyph": "checked", "label": "Achieved", "tone": "ink"},
    "objective.not-achieved": {"glyph": "open", "label": "Not achieved", "tone": "ink"},
    "objective.unknown-achievement": {
        "glyph": "unknown", "label": "Achievement unknown", "tone": "muted",
    },
    "finding.conflict": {"glyph": "problem", "label": "Conflicting evidence", "tone": "accent"},
    "requirement.not-evaluated": {
        "glyph": "unknown", "label": "Not evaluated", "tone": "muted",
    },
}


def resolve_role(role, *, glyphs, roles, palette):
    """Read one app-supplied mapping, glyph choice and effective palette."""
    return Information.cue("""
    {
        let appearance = mapping[requested]
        glyph: catalog[appearance.glyph]
        label: appearance.label
        color: colors[appearance.tone]
    }
    """, requested=role, catalog=glyphs, mapping=roles, colors=palette).export()


def effective_palette(base, override):
    """Use the identity's omitted values and validate the example's color slots."""
    inherited = Information.cue(
        '{for name, color in palette { (name): *color | _ }}', palette=base,
    )
    colors = Information.cue('{[string]: =~"^#[0-9a-fA-F]{6}$"}')
    return inherited & override & colors


def objective_roles(specification, achievement):
    """Classify the example's required inputs separately from outcome evidence."""
    if not specification.consistent():
        specified = "finding.conflict"
    else:
        known = [
            specification[field].determined() is True
            for field in ("statement", "criterion")
        ]
        specified = "objective.unspecified"
        if all(known):
            specified = "objective.specified"
        elif any(known):
            specified = "objective.partial"

    if not achievement.consistent():
        achieved = "finding.conflict"
    elif achievement.determined() is not True:
        achieved = "objective.unknown-achievement"
    elif achievement.export():
        achieved = "objective.achieved"
    else:
        achieved = "objective.not-achieved"
    return {"specification": specified, "achievement": achieved}


def main():
    shape = Information(statement=str, criterion=str)
    partial = shape & {"statement": "Circulate a manuscript"}
    specified = partial & {"criterion": "The circulation receipt is recorded"}
    achievement = Information(bool)
    examples = {
        "unresolved": objective_roles(shape, achievement),
        "partial": objective_roles(partial, achievement),
        "specified": objective_roles(specified, achievement),
        "achieved": objective_roles(specified, achievement & True),
        "conflicting_achievement": objective_roles(specified, achievement & True & False),
        "conflicting_specification": objective_roles(
            specified & {"criterion": "The receipt is absent"}, achievement,
        ),
    }
    palette = effective_palette(
        {"ink": "#29251F", "muted": "#605448", "accent": "#A23721"}, {},
    )
    resolved = {name: {
        dimension: resolve_role(role, glyphs=GLYPHS, roles=ROLES, palette=palette)
        for dimension, role in dimensions.items()
    } for name, dimensions in examples.items()}
    assert resolved["specified"]["achievement"] == resolved["partial"]["achievement"]
    assert resolved["specified"]["specification"] == resolved["achieved"]["specification"]
    assert resolved["conflicting_achievement"]["achievement"]["label"] == "Conflicting evidence"
    assert resolved["conflicting_specification"]["achievement"] == resolved["partial"]["achievement"]
    print(json.dumps(resolved, indent=2))


if __name__ == "__main__":
    main()
