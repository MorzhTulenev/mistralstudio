from datetime import timedelta
from pathlib import Path

from bass.schemas import BassGenerationInput, BassResult
from mistralai import workflows


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=5), retry_policy_max_attempts=1
)
async def generate_bass_job(job_id: str) -> BassResult:
    from bass.audio import analyze_audio, decode_audio
    from bass.generator import generate_bass
    from db.engine import get_session_maker
    from db.models.bass_job import BassJob

    async with get_session_maker()() as session:
        job = await session.get(BassJob, job_id)
        if job is None:
            raise ValueError("Задание не найдено")
        job.status = "processing"
        audio_data = job.audio_data
        filename = job.filename
        await session.commit()
    try:
        samples, sample_rate = decode_audio(audio_data, filename)
        features = analyze_audio(samples, sample_rate)
        result = generate_bass(features, Path(filename).stem)
    except Exception as error:
        async with get_session_maker()() as session:
            job = await session.get(BassJob, job_id)
            if job is not None:
                job.status = "failed"
                job.error = str(error)
                await session.commit()
        raise
    async with get_session_maker()() as session:
        job = await session.get(BassJob, job_id)
        if job is None:
            raise ValueError("Задание не найдено")
        job.status = "ready"
        job.error = None
        job.result = result.model_dump(mode="json")
        await session.commit()
    return result


@workflows.workflow.define(name="bass_generation")
class BassGenerationWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, data: BassGenerationInput) -> BassResult:
        return await generate_bass_job(data.job_id)
