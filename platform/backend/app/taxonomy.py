"""Fixed v0 annotation taxonomy."""

TAXONOMY = {
    "verdict": ["thumbs_up", "thumbs_down", "neutral"],
    "dimensions": {
        "factual_accuracy": {"type": "int", "min": 1, "max": 5},
        "tool_selection": {
            "type": "enum",
            "values": ["correct", "wrong_tool", "missing_tool", "extra_tool", "n_a"],
        },
        "groundedness": {
            "type": "enum",
            "values": ["fully", "partially", "unsupported", "n_a"],
        },
    },
}


def validate_annotation(verdict: str, dimensions: dict) -> list[str]:
    """Validate annotation against taxonomy. Returns list of error messages (empty = valid)."""
    errors = []

    if verdict not in TAXONOMY["verdict"]:
        errors.append(
            f"Invalid verdict {verdict!r}. Must be one of: {TAXONOMY['verdict']}"
        )

    for key, value in dimensions.items():
        if key not in TAXONOMY["dimensions"]:
            errors.append(f"Unknown dimension {key!r}")
            continue

        spec = TAXONOMY["dimensions"][key]
        if spec["type"] == "int":
            if not isinstance(value, int):
                errors.append(f"Dimension {key!r} must be an integer")
            elif not (spec["min"] <= value <= spec["max"]):
                errors.append(
                    f"Dimension {key!r} must be between {spec['min']} and {spec['max']}"
                )
        elif spec["type"] == "enum":
            if value not in spec["values"]:
                errors.append(
                    f"Dimension {key!r} must be one of: {spec['values']}"
                )

    return errors
