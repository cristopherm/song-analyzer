"""Pitch transposition using Spotify Pedalboard."""

import subprocess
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


def encode_mp3(path: Path) -> Path:
    """Encode a rendered WAV as a caller-owned 192 kbps MP3 file."""

    output = NamedTemporaryFile(delete=False, suffix=".mp3")
    output_path = Path(output.name)
    output.close()
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(path),
                "-codec:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(output_path),
            ],
            check=True,
            capture_output=True,
        )
        if output_path.stat().st_size == 0:
            raise AudioProcessingError("MP3 encoding produced an empty file")
        return output_path
    except AudioProcessingError:
        output_path.unlink(missing_ok=True)
        raise
    except (OSError, subprocess.CalledProcessError) as exc:
        output_path.unlink(missing_ok=True)
        raise AudioProcessingError("Could not encode transposed audio as MP3") from exc
