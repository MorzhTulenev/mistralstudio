import struct
import xml.etree.ElementTree as ET

from .music import NOTE_NAMES
from .schemas import BassNote, BassResult

_TICKS_PER_BEAT = 480


def midi_bytes(result: BassResult) -> bytes:
    events: list[tuple[int, int, bytes]] = []
    tempo = round(60_000_000 / result.bpm)
    events.append((0, 0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")))
    events.append((0, 0, b"\xff\x58\x04\x04\x02\x18\x08"))
    events.append((0, 0, b"\xc0\x20"))
    last_tick = 0
    for note in result.notes:
        start = round(note.start_beat * _TICKS_PER_BEAT)
        end = start + max(1, round(note.duration_beats * _TICKS_PER_BEAT))
        events.append((start, 2, bytes([0x90, note.midi, note.velocity])))
        events.append((end, 1, bytes([0x80, note.midi, 0])))
        last_tick = max(last_tick, end)
    events.append((last_tick, 3, b"\xff\x2f\x00"))
    events.sort(key=lambda event: (event[0], event[1]))
    track = bytearray()
    previous = 0
    for tick, _, event in events:
        track.extend(_vlq(tick - previous))
        track.extend(event)
        previous = tick
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, _TICKS_PER_BEAT)
    return header + b"MTrk" + struct.pack(">I", len(track)) + bytes(track)


def musicxml_bytes(result: BassResult) -> bytes:
    root = ET.Element("score-partwise", version="4.0")
    work = ET.SubElement(root, "work")
    ET.SubElement(work, "work-title").text = result.title
    part_list = ET.SubElement(root, "part-list")
    score_part = ET.SubElement(part_list, "score-part", id="P1")
    ET.SubElement(score_part, "part-name").text = "Bas"
    part = ET.SubElement(root, "part", id="P1")
    measure_count = max(
        1,
        int(
            (
                max(
                    (note.start_beat + note.duration_beats for note in result.notes),
                    default=4,
                )
                + 3
            )
            // 4
        ),
    )
    for measure_index in range(measure_count):
        measure_start = measure_index * 4
        measure_end = measure_start + 4
        measure = ET.SubElement(part, "measure", number=str(measure_index + 1))
        if measure_index == 0:
            attributes = ET.SubElement(measure, "attributes")
            ET.SubElement(attributes, "divisions").text = "4"
            key = ET.SubElement(attributes, "key")
            ET.SubElement(key, "fifths").text = "0"
            time = ET.SubElement(attributes, "time")
            ET.SubElement(time, "beats").text = "4"
            ET.SubElement(time, "beat-type").text = "4"
            clef = ET.SubElement(attributes, "clef")
            ET.SubElement(clef, "sign").text = "TAB"
            ET.SubElement(clef, "line").text = "5"
        cursor = measure_start
        for note in sorted(result.notes, key=lambda item: item.start_beat):
            note_start = max(cursor, note.start_beat)
            note_end = min(measure_end, note.start_beat + note.duration_beats)
            if note_end <= cursor or note.start_beat >= measure_end:
                continue
            if note_start > cursor:
                _add_note(measure, None, cursor, note_start - cursor)
                cursor = note_start
            if note_end > cursor:
                _add_note(measure, note, cursor, note_end - cursor)
                cursor = note_end
        if cursor < measure_end:
            _add_note(measure, None, cursor, measure_end - cursor)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _add_note(
    measure: ET.Element, note: BassNote | None, start: float, duration: float
) -> None:
    element = ET.SubElement(measure, "note")
    if note is None:
        ET.SubElement(element, "rest")
    else:
        pitch = ET.SubElement(element, "pitch")
        name = NOTE_NAMES[note.midi % 12]
        ET.SubElement(pitch, "step").text = name[0]
        if "#" in name:
            ET.SubElement(pitch, "alter").text = "1"
        ET.SubElement(pitch, "octave").text = str(note.midi // 12 - 1)
    ET.SubElement(element, "duration").text = str(max(1, round(duration * 4)))
    note_type = _note_type(duration)
    if note_type is not None:
        ET.SubElement(element, "type").text = note_type
    if note is not None:
        notations = ET.SubElement(element, "notations")
        technical = ET.SubElement(notations, "technical")
        ET.SubElement(technical, "string").text = str(note.string)
        ET.SubElement(technical, "fret").text = str(note.fret)


def _note_type(duration: float) -> str | None:
    return {4: "whole", 2: "half", 1: "quarter", 0.5: "eighth", 0.25: "sixteenth"}.get(
        round(duration, 2)
    )


def _vlq(value: int) -> bytes:
    result = [value & 0x7F]
    value >>= 7
    while value:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(result))
