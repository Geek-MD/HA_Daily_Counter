"""Helpers for evaluating counter trigger transitions."""

from datetime import datetime


def entered_target_state(
    old_state: str | None,
    new_state: str | None,
    target_state: str,
) -> bool:
    """Return whether an entity has just transitioned into its target state.

    Home Assistant also emits state-change events when only an entity attribute
    changes.  In those events the old and new state strings are identical and
    must not be counted as a new occurrence.
    """
    return new_state == target_state and old_state != target_state


def event_trigger_matches(
    old_state: str | None,
    new_state: str | None,
    event_type: str | None,
    target_type: str,
    old_updated: datetime | None = None,
) -> bool:
    """Count a fresh event timestamp, never an attribute update or restored value.

    Event entities keep the type in an attribute and the occurrence time in
    their state. Repeated occurrences of the same type must each count.
    """
    if old_state is None or old_state == "unavailable" or event_type != target_type:
        return False
    try:
        occurrence = datetime.fromisoformat(new_state or "")
    except ValueError:
        return False
    if occurrence.tzinfo is None:
        return False
    if old_state == "unknown":
        return old_updated is not None and occurrence > old_updated
    try:
        previous = datetime.fromisoformat(old_state)
    except ValueError:
        return False
    return previous.tzinfo is not None and occurrence > previous
