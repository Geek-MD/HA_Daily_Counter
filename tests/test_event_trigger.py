"""Event entities count occurrences, not the event type's state transitions."""

from datetime import datetime, timezone

import pytest

from custom_components.ha_daily_counter.trigger import event_trigger_matches

EARLIER = "2026-11-10T12:00:00+00:00"
LATER = "2026-11-10T12:00:01+00:00"


@pytest.mark.parametrize("event_type", ["motion", "ring", "pressed"])
def test_repeated_event_type_counts_each_occurrence(event_type: str) -> None:
    assert event_trigger_matches(EARLIER, LATER, event_type, event_type)
    assert event_trigger_matches(LATER, "2026-11-10T12:00:02+00:00", event_type, event_type)


@pytest.mark.parametrize(
    ("old", "new", "actual", "target"),
    [
        (EARLIER, LATER, "motion", "ring"),
        (EARLIER, EARLIER, "motion", "motion"),
        (LATER, EARLIER, "motion", "motion"),
        (None, LATER, "motion", "motion"),
        ("unavailable", LATER, "motion", "motion"),
        (EARLIER, "unavailable", "motion", "motion"),
        (EARLIER, "unknown", "motion", "motion"),
        (EARLIER, "invalid", "motion", "motion"),
        (EARLIER, "2026-11-10T12:00:01", "motion", "motion"),
        (EARLIER, LATER, None, "motion"),
    ],
)
def test_non_occurrences_are_ignored(
    old: str | None, new: str, actual: str | None, target: str
) -> None:
    assert not event_trigger_matches(old, new, actual, target)


def test_first_event_from_unknown_counts_but_restored_timestamp_does_not() -> None:
    previous_update = datetime(2026, 11, 10, 12, 0, 0, tzinfo=timezone.utc)
    assert event_trigger_matches("unknown", LATER, "ring", "ring", previous_update)
    assert not event_trigger_matches("unknown", EARLIER, "ring", "ring", previous_update)
    assert not event_trigger_matches("unknown", LATER, "ring", "ring")
