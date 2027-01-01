from .music import get_tuning, nearest_playable_midi, retab_notes
from .schemas import AudioFeatures, BassNote, BassResult, TuningId

_OFFSETS = [0, 0, 0, 3, 0, 5, 3, 0, 0, 0, 7, 5, 3, 0, 5, 3]
_RESTS = {3, 7, 11, 15}


def generate_bass(features: AudioFeatures, title: str) -> BassResult:
    if features.root == 2:
        tuning = get_tuning(TuningId.DROP_D_4)
    elif features.root == 11:
        tuning = get_tuning(TuningId.STANDARD_5)
    else:
        tuning = get_tuning(TuningId.STANDARD_4)
    lowest = tuning.open_midi[0]
    root_midi = lowest + (features.root - lowest % 12) % 12
    notes: list[BassNote] = []
    counter = 0
    for repeat in range(2):
        for index, offset in enumerate(_OFFSETS):
            if index in _RESTS:
                continue
            counter += 1
            start = repeat * 8 + index * 0.5
            midi = nearest_playable_midi(root_midi + offset, tuning)
            notes.append(
                BassNote(
                    id=f"n{counter:03d}",
                    start_beat=start,
                    duration_beats=0.5,
                    midi=midi,
                    velocity=112 if index % 4 == 0 else 96,
                    string=1,
                    fret=0,
                )
            )
    result = BassResult(
        title=title,
        bpm=features.bpm,
        root=features.root,
        root_name=features.root_name,
        key_label=features.key_label,
        tuning=tuning,
        features=features,
        notes=[],
    )
    result.notes = retab_notes(notes, tuning)
    return result
