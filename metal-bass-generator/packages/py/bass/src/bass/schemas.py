from enum import Enum

from pydantic import BaseModel, Field


class TuningId(str, Enum):
    STANDARD_4 = "standard_4"
    DROP_D_4 = "drop_d_4"
    STANDARD_5 = "standard_5"


class Tuning(BaseModel):
    id: TuningId
    name: str
    open_midi: list[int] = Field(min_length=4, max_length=5)


class AudioFeatures(BaseModel):
    duration_seconds: float = Field(gt=0)
    bpm: float = Field(gt=0)
    root: int = Field(ge=0, le=11)
    root_name: str
    key_label: str
    energy: float = Field(ge=0)
    onset_count: int = Field(ge=0)


class BassNote(BaseModel):
    id: str
    start_beat: float = Field(ge=0)
    duration_beats: float = Field(gt=0, le=16)
    midi: int = Field(ge=21, le=108)
    velocity: int = Field(default=100, ge=1, le=127)
    string: int = Field(ge=1, le=5)
    fret: int = Field(ge=0, le=24)


class BassResult(BaseModel):
    title: str
    bpm: float = Field(gt=0)
    root: int = Field(ge=0, le=11)
    root_name: str
    key_label: str
    tuning: Tuning
    features: AudioFeatures
    notes: list[BassNote]


class BassGenerationInput(BaseModel):
    job_id: str
