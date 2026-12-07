import pytest

from endlessplace.build import FPS, load_sounds, section_frames


def test_every_sound_splits_into_four_sections():
    for sound in load_sounds().values():
        counts = section_frames(sound, 4)
        assert len(counts) == 4 and min(counts) > FPS * 3


def test_cuts_land_on_the_nearest_frame_without_drift():
    sound = {"name": "x", "start_seconds": 0.012, "cut_seconds": [3.622, 7.245, 10.879], "end_seconds": 14.5}
    counts = section_frames(sound, 4)
    # Cumulative frames match each beat rounded from the start.
    assert [sum(counts[:i]) for i in range(1, 4)] == [108, 217, 326]
    assert sum(counts) == round((14.5 - 0.012) * FPS)


def test_wrong_number_of_clips_is_refused():
    with pytest.raises(ValueError, match="4 sections"):
        section_frames(next(iter(load_sounds().values())), 3)
