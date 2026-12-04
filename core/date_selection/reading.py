"""Presentation only: group identical generated explanations, not rule records."""
def distinct_explanations(values):
    # Exact equality only. Different conditions/wording must never be merged.
    # All per-rule records, identifiers and adjudications remain in the result.
    return '\n\n'.join(dict.fromkeys(value for value in values if value))
