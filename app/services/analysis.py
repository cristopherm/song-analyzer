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


def estimate_key(samples: np.ndarray, sample_rate: int) -> str:
    """Estimate a major/minor key with Krumhansl--Schmuckler profiles."""

    chroma = librosa.feature.chroma_cqt(y=samples, sr=sample_rate)
    pitch_classes = np.mean(chroma, axis=1)
    if not np.isfinite(pitch_classes).all() or np.allclose(pitch_classes, 0):
        raise AudioProcessingError("Could not estimate key from audio")

    candidates: list[tuple[float, str]] = []
    for tonic, note in enumerate(_NOTES):
        candidates.append((float(np.corrcoef(pitch_classes, np.roll(_MAJOR_PROFILE, tonic))[0, 1]), f"{note} major"))
        candidates.append((float(np.corrcoef(pitch_classes, np.roll(_MINOR_PROFILE, tonic))[0, 1]), f"{note} minor"))
    valid_candidates = [candidate for candidate in candidates if np.isfinite(candidate[0])]
    if not valid_candidates:
        raise AudioProcessingError("Could not estimate key from audio")
    return max(valid_candidates, key=lambda candidate: candidate[0])[1]


def analyze_audio(path: Path) -> dict[str, float | str]:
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
        return {"bpm": bpm, "key": estimate_key(samples, sample_rate), "duration_seconds": duration}
    except AudioProcessingError:
        raise
    except Exception as exc:
        raise AudioProcessingError("Could not analyze audio") from exc
