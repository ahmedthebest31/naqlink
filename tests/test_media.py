from subtitles import find_sidecar, load_track, srt_to_vtt
from watch_state import WatchStore

SRT = """1
00:00:01,000 --> 00:00:03,500
\u0645\u0631\u062d\u0628\u0627 \u0628\u0643

2
00:00:04,000 --> 00:00:06,000
Second line
"""


def test_srt_to_vtt_keeps_text_and_fixes_timestamps():
    vtt = srt_to_vtt(SRT)
    assert vtt.startswith("WEBVTT")
    assert "00:00:01.000 --> 00:00:03.500" in vtt
    assert "\u0645\u0631\u062d\u0628\u0627 \u0628\u0643" in vtt
    assert "Second line" in vtt
    assert "\n1\n" not in vtt


def test_srt_to_vtt_handles_short_milliseconds():
    vtt = srt_to_vtt("1\n00:00:01,5 --> 00:00:02,25\nhi\n")
    assert "00:00:01.500 --> 00:00:02.250" in vtt


def test_load_track_passes_vtt_through(tmp_path):
    path = tmp_path / "a.vtt"
    path.write_text("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nhi\n", encoding="utf-8")
    assert load_track(path).startswith("WEBVTT")


def test_load_track_converts_srt(tmp_path):
    path = tmp_path / "a.srt"
    path.write_text(SRT, encoding="utf-8")
    assert load_track(path).startswith("WEBVTT")


def test_find_sidecar(tmp_path):
    video = tmp_path / "movie.mp4"
    video.write_bytes(b"\x00")
    assert find_sidecar(video) is None
    (tmp_path / "movie.srt").write_text(SRT, encoding="utf-8")
    assert find_sidecar(video).name == "movie.srt"


def test_watch_store_round_trip(tmp_path):
    store = WatchStore(tmp_path / "state.json")
    store.record("movie|123", "phone", 615.0, 3600.0, "movie.mp4")
    assert store.get("movie|123", "phone")["position"] == 615.0


def test_watch_store_is_per_device(tmp_path):
    store = WatchStore(tmp_path / "state.json")
    store.record("movie", "phone", 615.0, 3600.0, "movie.mp4")
    store.record("movie", "tv", 30.0, 3600.0, "movie.mp4")
    assert store.get("movie", "tv")["position"] == 30.0


def test_watch_store_latest_for_any_device(tmp_path):
    store = WatchStore(tmp_path / "state.json")
    store.record("movie", "phone", 615.0, 3600.0, "movie.mp4")
    assert store.get("movie")["position"] == 615.0


def test_continue_watching_skips_finished_and_early(tmp_path):
    store = WatchStore(tmp_path / "state.json")
    store.record("done", "phone", 3599.0, 3600.0, "done.mp4")
    store.record("early", "phone", 2.0, 3600.0, "early.mp4")
    store.record("middle", "phone", 600.0, 3600.0, "middle.mp4")
    items = store.continue_watching()
    assert [item["key"] for item in items] == ["middle"]


def test_watch_store_persists(tmp_path):
    path = tmp_path / "state.json"
    WatchStore(path).record("movie", "phone", 100.0, 3600.0, "movie.mp4")
    assert WatchStore(path).get("movie", "phone")["position"] == 100.0
