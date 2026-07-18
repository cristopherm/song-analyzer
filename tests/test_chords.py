import numpy as np

from app.services.analysis import _chord_segments_from_chroma, estimate_chords


def test_decodes_and_consolidates_major_chords_from_chroma():
    chroma = np.zeros((12, 8), dtype=float)
    chroma[[0, 4, 7], :4] = 1.0  # C major
    chroma[[7, 11, 2], 4:] = 1.0  # G major

    chords = _chord_segments_from_chroma(chroma, sample_rate=8_192, duration_seconds=2.0)

    assert [segment["chord"] for segment in chords] == ["C major", "G major"]
    assert chords[0]["start_seconds"] == 0.0
    assert chords[-1]["end_seconds"] == 2.0


def test_returns_no_chords_for_silence():
    assert estimate_chords(np.zeros(22_050), sample_rate=22_050, duration_seconds=1.0) == []
