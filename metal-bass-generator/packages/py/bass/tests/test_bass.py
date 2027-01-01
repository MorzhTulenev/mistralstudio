import wave
from pathlib import Path

import numpy as np
import pytest
from bass.audio import analyze_audio, decode_audio
from bass.export import midi_bytes, musicxml_bytes
from bass.generator import generate_bass
from bass.music import find_fret, get_tuning
from bass.schemas import AudioFeatures, TuningId


def make_wav(path: Path, frequency: float = 82.4069, seconds: float = 4) -> bytes:
    rate = 22050
    samples = (
        0.2 * np.sin(2 * np.pi * frequency * np.arange(rate * seconds) / rate)
    ).astype(np.float32)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes((samples * 32767).astype("<i2").tobytes())
    return path.read_bytes()


def test_decode_and_generate(tmp_path: Path) -> None:
    data = make_wav(tmp_path / "test.wav")
    samples, rate = decode_audio(data, "test.wav")
    features = analyze_audio(samples, rate)
    result = generate_bass(features, "Тест")
    assert result.notes
    assert result.bpm > 0
    assert midi_bytes(result).startswith(b"MThd")
    assert musicxml_bytes(result).startswith(b"<?xml")


def test_fret_and_tuning() -> None:
    tuning = get_tuning(TuningId.STANDARD_4)
    assert find_fret(28, tuning) == (4, 0)
    assert find_fret(33, tuning) == (3, 0)
    assert find_fret(29, tuning) == (4, 1)
    with pytest.raises(ValueError):
        find_fret(21, tuning)


def test_drop_d_is_selected_for_d_root() -> None:
    features = AudioFeatures(
        duration_seconds=4,
        bpm=160,
        root=2,
        root_name="D",
        key_label="D минор",
        energy=0.1,
        onset_count=8,
    )
    result = generate_bass(features, "D")
    assert result.tuning.id == TuningId.DROP_D_4
