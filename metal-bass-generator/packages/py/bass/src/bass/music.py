from .schemas import BassNote, Tuning, TuningId

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

_TUNING_DATA = {
    TuningId.STANDARD_4: ("Стандартный 4-струнный", [28, 33, 38, 43]),
    TuningId.DROP_D_4: ("Drop D 4-струнный", [26, 33, 38, 43]),
    TuningId.STANDARD_5: ("Стандартный 5-струнный", [23, 28, 33, 38, 43]),
}


def get_tuning(tuning_id: TuningId) -> Tuning:
    name, open_midi = _TUNING_DATA[tuning_id]
    return Tuning(id=tuning_id, name=name, open_midi=open_midi)


def all_tunings() -> list[Tuning]:
    return [get_tuning(tuning_id) for tuning_id in TuningId]


def midi_to_name(midi: int) -> str:
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


def find_fret(midi: int, tuning: Tuning) -> tuple[int, int]:
    candidates: list[tuple[int, int, int]] = []
    for index, open_midi in enumerate(tuning.open_midi):
        fret = midi - open_midi
        if 0 <= fret <= 24:
            string = len(tuning.open_midi) - index
            candidates.append((fret, -string, string))
    if not candidates:
        raise ValueError(f"Нота {midi_to_name(midi)} не доступна на выбранном строе")
    fret, _, string = min(candidates)
    return string, fret


def nearest_playable_midi(midi: int, tuning: Tuning) -> int:
    try:
        find_fret(midi, tuning)
        return midi
    except ValueError:
        pass
    for distance in range(1, 25):
        for candidate in (midi - distance, midi + distance):
            if not 21 <= candidate <= 108:
                continue
            try:
                find_fret(candidate, tuning)
                return candidate
            except ValueError:
                continue
    raise ValueError("Не удалось подобрать играбельную ноту")


def retab_notes(notes: list[BassNote], tuning: Tuning) -> list[BassNote]:
    for note in notes:
        note.string, note.fret = find_fret(note.midi, tuning)
    return notes
