from bass.music import all_tunings
from bass.schemas import Tuning
from fastapi import APIRouter

router = APIRouter(tags=["bass"])


@router.get("", response_model=list[Tuning])
def list_tunings() -> list[Tuning]:
    return all_tunings()
