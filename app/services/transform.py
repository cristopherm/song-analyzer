"""Pitch transposition using Spotify Pedalboard."""

from pathlib import Path
from tempfile import NamedTemporaryFile

import librosa
import numpy as np
import soundfile as sf
from pedalboard import Pedalboard, PitchShift

from app.core.exceptions import AudioProcessingError


def transpose_audio(path: Path, semitones: int) -> Path:
    """Render a pitch-shifted WAV and return its caller-owned temporary path."""

    output = NamedTemporaryFile(delete=False, suffix=".wav")
    output_path = Path(output.name)
    output.close()
    try:
        samples, sample_rate = librosa.load(path, sr=None, mono=False)
        if samples.size == 0 or sample_rate <= 0:
            raise AudioProcessingError("Audio file contains no decodable samples")
        channels_first = np.atleast_2d(samples).astype(np.float32, copy=False)
        processed = Pedalboard([PitchShift(semitones=semitones)])(
            channels_first, sample_rate=float(sample_rate)
        )
        sf.write(output_path, np.asarray(processed).T, sample_rate, format="WAV")
        return output_path
    except AudioProcessingError:
        output_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        output_path.unlink(missing_ok=True)
        raise AudioProcessingError("Could not transpose audio") from exc
