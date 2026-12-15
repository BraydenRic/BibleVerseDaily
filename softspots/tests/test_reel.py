import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from softspots.cli import main
from softspots.frames import FPS, HEIGHT, WIDTH, FrameError, image_frames, video_frames
from softspots.overlay import QUESTION_MAX_WIDTH, _font, QUESTION_FONT_SIZE, number_layer, question_layer, wrap_lines
from softspots.reel import build_reel
from softspots.scenes import find_scenes


def _picture(path: Path, size=(1080, 1920), color=(40, 60, 90)) -> Path:
    Image.new("RGB", size, color).save(path)
    return path


def _clip(path: Path, seconds: float, size="720x1280") -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=24",
                    "-t", str(seconds), "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def _probe(path: Path) -> dict:
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def test_picture_frames_fill_the_screen_and_push_in(tmp_path):
    # A square picture must be cropped to fill 9:16, not squashed or letterboxed.
    picture = Image.new("RGB", (1600, 1600), (0, 0, 0))
    picture.paste((255, 255, 255), (700, 700, 900, 900))  # a white square in the middle
    picture.save(tmp_path / "square.png")

    frames = list(image_frames(tmp_path / "square.png", 10))
    assert len(frames) == 10
    assert all(frame.size == (WIDTH, HEIGHT) for frame in frames)

    def white_width(frame):
        row = frame.convert("L").crop((0, HEIGHT // 2, WIDTH, HEIGHT // 2 + 1)).tobytes()
        return sum(1 for value in row if value > 128)

    # The middle square grows as the camera pushes in.
    assert white_width(frames[-1]) > white_width(frames[0])


def test_unreadable_picture(tmp_path):
    (tmp_path / "broken.jpg").write_bytes(b"not an image")
    with pytest.raises(FrameError, match="broken.jpg"):
        list(image_frames(tmp_path / "broken.jpg", 3))


def test_short_clip_holds_its_last_frame(tmp_path, capsys):
    clip = _clip(tmp_path / "short.mp4", 0.5)
    frames = list(video_frames(clip, FPS))  # asks for 1 second
    assert len(frames) == FPS
    assert frames[-1].tobytes() == frames[-2].tobytes()
    assert "holding its last frame" in capsys.readouterr().err


def test_unreadable_clip(tmp_path):
    (tmp_path / "broken.mp4").write_bytes(b"not a video")
    with pytest.raises(FrameError, match="broken.mp4"):
        list(video_frames(tmp_path / "broken.mp4", 3))


def test_long_questions_wrap_inside_the_screen():
    font = _font(QUESTION_FONT_SIZE)
    lines = wrap_lines("where are you sleeping the hardest tonight while it storms outside?", font,
                       QUESTION_MAX_WIDTH)
    assert len(lines) > 1
    layer = question_layer("where are you sleeping the hardest tonight while it storms outside?")
    assert layer.size == (WIDTH, HEIGHT)


def test_empty_question_is_refused():
    with pytest.raises(ValueError):
        question_layer("   ")


def test_number_sits_near_the_top_and_stays_small():
    alpha = number_layer(7).getchannel("A")
    left, top, right, bottom = alpha.point(lambda value: 255 if value > 200 else 0).getbbox()
    assert top < HEIGHT * 0.2
    assert right - left < WIDTH * 0.15
    # Nothing at all in the lower part of the screen, where the view is.
    assert alpha.crop((0, HEIGHT // 3, WIDTH, HEIGHT)).getbbox() is None


def test_mixed_reel_renders_to_instagram_spec(tmp_path):
    folder = tmp_path / "winter"
    folder.mkdir()
    _picture(folder / "01.jpg")
    _clip(folder / "02.mp4", 1)
    _picture(folder / "03.png", size=(768, 1344), color=(90, 60, 40))
    output = tmp_path / "out" / "winter.mp4"

    build_reel(find_scenes(folder), output, intro_seconds=0.5, scene_seconds=0.5)

    info = _probe(output)
    video = next(stream for stream in info["streams"] if stream["codec_type"] == "video")
    audio = [stream for stream in info["streams"] if stream["codec_type"] == "audio"]
    assert (video["width"], video["height"]) == (WIDTH, HEIGHT)
    assert video["pix_fmt"] == "yuv420p"
    assert video["r_frame_rate"] == f"{FPS}/1"
    assert video["nb_frames"] == str(round(0.5 * FPS) * 4)
    assert len(audio) == 1
    # The thumbnail is the question screen, and no half-written file is left.
    assert Image.open(output.with_suffix(".jpg")).size == (WIDTH, HEIGHT)
    assert sorted(path.name for path in output.parent.iterdir()) == ["winter.jpg", "winter.mp4"]


def test_cli_reports_errors_without_a_traceback(tmp_path, capsys):
    assert main(["build", str(tmp_path / "missing")]) == 1
    assert "error:" in capsys.readouterr().err


def test_failed_render_leaves_no_partial_file(tmp_path):
    folder = tmp_path / "bad"
    folder.mkdir()
    _picture(folder / "01.jpg")
    (folder / "02.jpg").write_bytes(b"broken")
    output = tmp_path / "out" / "bad.mp4"
    with pytest.raises(FrameError):
        build_reel(find_scenes(folder), output, intro_seconds=0.2, scene_seconds=0.2)
    assert not output.exists()
    assert not list(output.parent.glob(".*partial*"))


def test_emoji_in_the_question_are_refused_with_a_pointer_to_the_caption():
    with pytest.raises(ValueError, match="caption"):
        question_layer("where are you shitting the hardest? 🚽")


def test_punctuation_people_actually_type_is_fine():
    question_layer("you haven’t slept in 5 days… which bed — #1 or “2”? café")


def _two_picture_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "toilets"
    folder.mkdir()
    _picture(folder / "01.jpg")
    _picture(folder / "02.jpg")
    return folder


def test_cli_uses_the_folders_question(tmp_path, capsys):
    folder = _two_picture_folder(tmp_path)
    (folder / "question.txt").write_text("where are you shitting the hardest?")
    output = tmp_path / "out.mp4"
    assert main(["build", str(folder), "-o", str(output), "--intro-seconds", "0.1", "--seconds", "0.1"]) == 0
    assert 'question (question.txt): "where are you shitting the hardest?"' in capsys.readouterr().out


def test_cli_flag_beats_the_folders_question(tmp_path, capsys):
    folder = _two_picture_folder(tmp_path)
    (folder / "question.txt").write_text("from the file")
    output = tmp_path / "out.mp4"
    assert main(["build", str(folder), "-o", str(output), "--question", "from the flag",
                 "--intro-seconds", "0.1", "--seconds", "0.1"]) == 0
    assert 'question (--question): "from the flag"' in capsys.readouterr().out


def test_cli_falls_back_to_the_default_question(tmp_path, capsys):
    folder = _two_picture_folder(tmp_path)
    assert main(["build", str(folder), "-o", str(tmp_path / "out.mp4"),
                 "--intro-seconds", "0.1", "--seconds", "0.1"]) == 0
    assert "question (default)" in capsys.readouterr().out


def test_cli_reports_emoji_as_an_error_not_a_traceback(tmp_path, capsys):
    folder = _two_picture_folder(tmp_path)
    (folder / "question.txt").write_text("which toilet? 🚽")
    assert main(["build", str(folder), "-o", str(tmp_path / "out.mp4")]) == 1
    assert "caption" in capsys.readouterr().err
    assert not (tmp_path / "out.mp4").exists()


def test_song_cuts_land_on_every_measured_hit():
    from softspots.reel import _frame_counts, song_cut_times
    hits = [3.627, 6.729, 9.861, 12.689, 15.897, 18.997, 22.130]
    cuts = song_cut_times(hits, 3.067, 6)
    assert cuts == hits
    intro, counts = _frame_counts(cuts, 6)
    # Every cut sits on the frame nearest its exact time, all the way to the end.
    frame = intro
    assert abs(frame / FPS - hits[0]) <= 0.5 / FPS
    for cut, count in zip(cuts[1:], counts):
        frame += count
        assert abs(frame / FPS - cut) <= 0.5 / FPS


def test_song_cuts_continue_past_the_measured_hits():
    from softspots.reel import song_cut_times
    assert song_cut_times([1.0, 4.0], 3.0, 3) == [1.0, 4.0, 7.0, 10.0]


def test_bad_cut_times_are_refused():
    from softspots.reel import _frame_counts
    with pytest.raises(ValueError):
        _frame_counts([3.0, 2.0, 4.0], 2)
    with pytest.raises(ValueError, match="need 3"):
        _frame_counts([1.0, 2.0], 2)


def test_cli_cuts_on_the_songs_hits_by_default(tmp_path, monkeypatch, capsys):
    from softspots import cli
    monkeypatch.setattr(cli, "load_account", lambda: {"audio": {"hit_seconds": [0.2, 0.5, 0.8], "bar_seconds": 0.3}})
    folder = tmp_path / "beds"
    folder.mkdir()
    _picture(folder / "01.jpg")
    _picture(folder / "02.jpg")
    output = tmp_path / "out.mp4"
    assert cli.main(["build", str(folder), "-o", str(output)]) == 0
    assert "on the song's measured hits" in capsys.readouterr().out
    video = next(s for s in _probe(output)["streams"] if s["codec_type"] == "video")
    assert video["nb_frames"] == str(round(0.8 * FPS))


def test_a_label_is_drawn_under_the_number():
    def text_box(layer):
        # Only the solid white text: a labelled scene also has a faint dark fade from the top edge.
        return layer.getchannel("A").point(lambda alpha: 255 if alpha == 255 else 0).getbbox()

    plain = text_box(number_layer(3))
    labelled = text_box(number_layer(3, "flamingo raft"))
    assert labelled[3] > plain[3]          # extends further down: the label sits under the number
    assert labelled[1] == plain[1]         # the number itself does not move


def test_the_instruction_sits_under_the_question():
    alone = question_layer("stuck on an island with your best friend").getchannel("A")
    both = question_layer("stuck on an island with your best friend", "pick one thing to bring").getchannel("A")
    solid = [image.point(lambda alpha: 255 if alpha == 255 else 0).getbbox() for image in (alone, both)]
    assert solid[1][1] == solid[0][1]      # the question does not move
    assert solid[1][3] > solid[0][3]       # the instruction is below it
