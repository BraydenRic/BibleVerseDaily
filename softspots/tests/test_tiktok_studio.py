from datetime import datetime

from softspots.tiktok_studio import commands, day_label, listed_time


def test_date_picker_and_list_labels_match_tiktok_studio():
    assert day_label(datetime(2026, 12, 21, 19)) == "Monday, December 21st, 2026"
    assert day_label(datetime(2026, 12, 12, 12)) == "Saturday, December 12th, 2026"
    assert day_label(datetime(2026, 12, 22, 12)) == "Tuesday, December 22nd, 2026"
    assert listed_time(datetime(2026, 12, 21, 19)) == "Dec 21, 7:00 PM"
    assert listed_time(datetime(2026, 12, 22, 12)) == "Dec 22, 12:00 PM"


def test_the_guard_checks_the_slot_before_scheduling():
    batch = commands("31-where-are-you-bathing-the-hardest", datetime(2026, 12, 19, 12)).splitlines()
    guard = next(i for i, line in enumerate(batch) if "checks not clear" in line)
    schedule = next(i for i, line in enumerate(batch) if "name: 'Schedule', exact: true" in line)
    assert guard < schedule
    assert "Dec 19, 2026" in batch[guard] and "12:00" in batch[guard]
    assert "31-where-are-you-bathing-the-hardest.mp4" in "\n".join(batch)
