import tempfile
from pathlib import Path

import miniaudio
import numpy as np

from .music import NOTE_NAMES
from .schemas import AudioFeatures

SAMPLE_RATE = 22050
MAX_DURATION_SECONDS = 600.0


def decode_audio(data: bytes, filename: str) -> tuple[np.ndarray, int]:
    suffix = Path(filename).suffix.lower() or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix) as temporary:
        temporary.write(data)
        temporary.flush()
        try:
            decoded = miniaudio.decode_file(
                temporary.name,
                output_format=miniaudio.SampleFormat.FLOAT32,
                nchannels=1,
                sample_rate=SAMPLE_RATE,
            )
        except Exception as error:
            raise ValueError(
                "Не удалось декодировать аудио. Загрузите MP3 или WAV."
            ) from error
    raw = decoded.samples
    if isinstance(raw, (bytes, bytearray)):
        samples = np.frombuffer(raw, dtype=np.float32)
    else:
        samples = np.asarray(raw, dtype=np.float32)
    if samples.size == 0:
        raise ValueError("Аудиофайл пуст")
    duration = samples.size / decoded.sample_rate
    if duration > MAX_DURATION_SECONDS:
        raise ValueError("Длительность песни превышает 10 минут")
    return samples, decoded.sample_rate


def analyze_audio(samples: np.ndarray, sample_rate: int) -> AudioFeatures:
    duration = samples.size / sample_rate
    frame = 1024
    hop = 512
    if samples.size < frame:
        samples = np.pad(samples, (0, frame - samples.size))
    frames = np.lib.stride_tricks.sliding_window_view(samples, frame)[::hop]
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)
    onset = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
    bpm = _estimate_bpm(onset, sample_rate / hop)
    chroma = _chroma(samples, sample_rate)
    root = int(np.argmax(chroma))
    minor = chroma[(root + 3) % 12] >= chroma[(root + 4) % 12]
    key_label = f"{NOTE_NAMES[root]} {'минор' if minor else 'мажор'}"
    threshold = float(np.mean(onset) + np.std(onset))
    onset_count = int(
        np.sum(
            (onset[1:-1] > onset[:-2])
            & (onset[1:-1] >= onset[2:])
            & (onset[1:-1] > threshold)
        )
    )
    return AudioFeatures(
        duration_seconds=round(duration, 2),
        bpm=bpm,
        root=root,
        root_name=NOTE_NAMES[root],
        key_label=key_label,
        energy=round(float(np.mean(rms)), 6),
        onset_count=onset_count,
    )


def _estimate_bpm(onset: np.ndarray, frame_rate: float) -> float:
    if onset.size < 16 or float(np.std(onset)) < 1e-7:
        return 140.0
    centered = onset - np.mean(onset)
    size = 1 << (2 * centered.size - 1).bit_length()
    spectrum = np.fft.rfft(centered, n=size)
    correlation = np.fft.irfft(spectrum * np.conj(spectrum), n=size)[: centered.size]
    min_lag = max(1, int(60 * frame_rate / 200))
    max_lag = min(correlation.size - 1, int(60 * frame_rate / 70))
    if max_lag <= min_lag:
        return 140.0
    lag = min_lag + int(np.argmax(correlation[min_lag : max_lag + 1]))
    bpm = 60 * frame_rate / lag
    while bpm < 90:
        bpm *= 2
    while bpm > 200:
        bpm /= 2
    return round(bpm, 1)


def _chroma(samples: np.ndarray, sample_rate: int) -> np.ndarray:
    frame = 4096
    hop = 2048
    if samples.size < frame:
        samples = np.pad(samples, (0, frame - samples.size))
    starts = np.arange(0, samples.size - frame + 1, hop)
    if starts.size > 256:
        indexes = np.linspace(0, starts.size - 1, 256).astype(int)
        starts = starts[indexes]
    window = np.hanning(frame)
    frequencies = np.fft.rfftfreq(frame, 1 / sample_rate)
    mask = (frequencies >= 45) & (frequencies <= 2000)
    selected_frequencies = frequencies[mask]
    chroma = np.zeros(12, dtype=np.float64)
    for start in starts:
        spectrum = np.abs(np.fft.rfft(samples[start : start + frame] * window))
        magnitudes = spectrum[mask]
        midi = 69 + 12 * np.log2(selected_frequencies / 440)
        pitch_classes = np.rint(midi).astype(int) % 12
        weights = magnitudes * magnitudes * (1 + 2 * (selected_frequencies < 200))
        np.add.at(chroma, pitch_classes, weights)
    if not np.any(chroma):
        chroma[4] = 1
    return chroma / np.max(chroma)
