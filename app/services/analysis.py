"""Musical feature extraction using Librosa."""

from pathlib import Path

import librosa
import numpy as np

from app.core.exceptions import AudioProcessingError

_NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
_MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)
_CHORD_HOP_LENGTH = 2_048
_TRIAD_LABELS = tuple(f"{note} major" for note in _NOTES) + tuple(
    f"{note} minor" for note in _NOTES
)
_CHORD_LABELS = _TRIAD_LABELS + ("N",)


def _chord_templates() -> np.ndarray:
    """Build normalized chroma templates for major and minor triads."""

    templates = np.zeros((len(_TRIAD_LABELS), len(_NOTES)), dtype=np.float64)
    for root in range(len(_NOTES)):
        templates[root, (root, (root + 4) % 12, (root + 7) % 12)] = 1
        templates[root + 12, (root, (root + 3) % 12, (root + 7) % 12)] = 1
    return templates / np.linalg.norm(templates, axis=1, keepdims=True)


_CHORD_TEMPLATES = _chord_templates()


def estimate_key(samples: np.ndarray, sample_rate: int) -> str:
    """Estimate a major/minor key with Krumhansl--Schmuckler profiles."""

    chroma = librosa.feature.chroma_cqt(y=samples, sr=sample_rate)
    pitch_classes = np.mean(chroma, axis=1)
    if not np.isfinite(pitch_classes).all() or np.allclose(pitch_classes, 0):
        raise AudioProcessingError("Could not estimate key from audio")

    candidates: list[tuple[float, str]] = []
    for tonic, note in enumerate(_NOTES):
        major_score = float(np.corrcoef(pitch_classes, np.roll(_MAJOR_PROFILE, tonic))[0, 1])
        minor_score = float(np.corrcoef(pitch_classes, np.roll(_MINOR_PROFILE, tonic))[0, 1])
        candidates.append((major_score, f"{note} major"))
        candidates.append((minor_score, f"{note} minor"))
    valid_candidates = [candidate for candidate in candidates if np.isfinite(candidate[0])]
    if not valid_candidates:
        raise AudioProcessingError("Could not estimate key from audio")
    return max(valid_candidates, key=lambda candidate: candidate[0])[1]


def _chord_segments_from_chroma(
    chroma: np.ndarray, sample_rate: int, duration_seconds: float
) -> list[dict[str, float | str]]:
    """Decode smoothed chroma observations into consolidated chord segments."""

    if chroma.ndim != 2 or chroma.shape[1] == 0 or not np.isfinite(chroma).all():
        return []

    triad_scores = _CHORD_TEMPLATES @ chroma
    no_chord_score = np.full((1, chroma.shape[1]), 0.65)
    scores = np.vstack((triad_scores, no_chord_score))
    scores -= np.max(scores, axis=0, keepdims=True)
    probabilities = np.exp(scores * 8.0)
    probabilities /= np.sum(probabilities, axis=0, keepdims=True)
    transition = librosa.sequence.transition_loop(len(_CHORD_LABELS), 0.95)
    states = librosa.sequence.viterbi_discriminative(probabilities, transition)
    frame_times = librosa.frames_to_time(
        np.arange(chroma.shape[1]), sr=sample_rate, hop_length=_CHORD_HOP_LENGTH
    )

    segments: list[dict[str, float | str]] = []
    start_frame = 0
    for frame in range(1, len(states) + 1):
        if frame != len(states) and states[frame] == states[start_frame]:
            continue
        start = float(frame_times[start_frame])
        end = float(frame_times[frame]) if frame < len(states) else duration_seconds
        end = min(end, duration_seconds)
        if end > start:
            segments.append(
                {
                    "chord": _CHORD_LABELS[int(states[start_frame])],
                    "start_seconds": start,
                    "end_seconds": end,
                }
            )
        start_frame = frame
    return segments


def estimate_chords(
    samples: np.ndarray, sample_rate: int, duration_seconds: float
) -> list[dict[str, float | str]]:
    """Estimate a time-aligned sequence of major and minor triads."""

    if np.max(np.abs(samples)) < 1e-5:
        return []
    harmonic = librosa.effects.harmonic(samples, margin=4.0)
    chroma = librosa.feature.chroma_cens(
        y=harmonic, sr=sample_rate, hop_length=_CHORD_HOP_LENGTH
    )
    return _chord_segments_from_chroma(chroma, sample_rate, duration_seconds)


def analyze_audio(
    path: Path, include_chords: bool = False
) -> dict[str, float | str | list[dict[str, float | str]]]:
    """Return tempo, estimated key, and duration for a local audio file."""

    try:
        samples, sample_rate = librosa.load(path, sr=None, mono=True)
        if samples.size == 0 or sample_rate <= 0:
            raise AudioProcessingError("Audio file contains no decodable samples")
        tempo, _ = librosa.beat.beat_track(y=samples, sr=sample_rate)
        bpm = float(np.asarray(tempo).reshape(-1)[0])
        duration = float(librosa.get_duration(y=samples, sr=sample_rate))
        if not np.isfinite(bpm) or bpm <= 0 or not np.isfinite(duration) or duration <= 0:
            raise AudioProcessingError("Could not calculate audio features")
        return {
            "bpm": bpm,
            "key": estimate_key(samples, sample_rate),
            "duration_seconds": duration,
            "chords": estimate_chords(samples, sample_rate, duration) if include_chords else [],
        }
    except AudioProcessingError:
        raise
    except Exception as exc:
        raise AudioProcessingError("Could not analyze audio") from exc
