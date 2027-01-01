import re
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import structlog
from bass.export import midi_bytes, musicxml_bytes
from bass.music import retab_notes
from bass.schemas import BassGenerationInput, BassResult
from db.engine import get_session_maker
from db.models.bass_job import BassJob
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from mistralai_capabilities.workflows.client import start_workflow
from pydantic import BaseModel

router = APIRouter(tags=["bass"])
logger = structlog.get_logger(__name__)
MAX_FILE_SIZE = 50 * 1024 * 1024
ALLOWED_SUFFIXES = {".mp3", ".wav"}


class JobResponse(BaseModel):
    id: str
    filename: str
    status: str
    error: str | None
    result: BassResult | None


def _response(job: BassJob) -> JobResponse:
    return JobResponse(
        id=job.id,
        filename=job.filename,
        status=job.status,
        error=job.error,
        result=BassResult.model_validate(job.result) if job.result else None,
    )


async def _get_job(job_id: str) -> BassJob:
    async with get_session_maker()() as session:
        job = await session.get(BassJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Задание не найдено")
        return job


@router.post("", response_model=JobResponse, status_code=202)
async def create_job(file: Annotated[UploadFile, File()]) -> JobResponse:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Поддерживаются только MP3 и WAV")
    data = await file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="Файл превышает 50 МБ")
    job_id = uuid4().hex
    async with get_session_maker()() as session:
        job = BassJob(
            id=job_id,
            filename=file.filename or f"song{suffix}",
            content_type=file.content_type or "application/octet-stream",
            audio_data=data,
            status="pending",
        )
        session.add(job)
        await session.commit()
    from worker.workflows.bass_generation import BassGenerationWorkflow

    try:
        await start_workflow(
            BassGenerationWorkflow,
            BassGenerationInput(job_id=job_id),
            wait_for_result=False,
        )
    except Exception as error:
        logger.exception("workflow_start_failed", job_id=job_id, error=str(error))
        async with get_session_maker()() as session:
            job = await session.get(BassJob, job_id)
            if job is not None:
                job.status = "failed"
                job.error = "Не удалось запустить обработку"
                await session.commit()
        raise HTTPException(
            status_code=502, detail="Не удалось запустить обработку"
        ) from error
    async with get_session_maker()() as session:
        job = await session.get(BassJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Задание не найдено")
        return _response(job)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str) -> JobResponse:
    return _response(await _get_job(job_id))


@router.put("/{job_id}", response_model=JobResponse)
async def update_job(job_id: str, updated: BassResult) -> JobResponse:
    async with get_session_maker()() as session:
        job = await session.get(BassJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Задание не найдено")
        try:
            retab_notes(updated.notes, updated.tuning)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        job.result = updated.model_dump(mode="json")
        job.status = "ready"
        job.error = None
        await session.commit()
        return _response(job)


@router.get("/{job_id}/midi")
async def download_midi(job_id: str) -> Response:
    job = await _get_job(job_id)
    if not job.result:
        raise HTTPException(status_code=409, detail="Результат ещё не готов")
    result = BassResult.model_validate(job.result)
    filename = _download_name(result.title, ".mid")
    return Response(
        content=midi_bytes(result),
        media_type="audio/midi",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{job_id}/musicxml")
async def download_musicxml(job_id: str) -> Response:
    job = await _get_job(job_id)
    if not job.result:
        raise HTTPException(status_code=409, detail="Результат ещё не готов")
    result = BassResult.model_validate(job.result)
    filename = _download_name(result.title, ".musicxml")
    return Response(
        content=musicxml_bytes(result),
        media_type="application/vnd.recordare.musicxml+xml",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _download_name(title: str, suffix: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(title).stem).strip("_") or "bass"
    return f"{stem}{suffix}"
