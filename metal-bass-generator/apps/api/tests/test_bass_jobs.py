import math
import struct
import wave
from io import BytesIO

import api.routers.api.bass.jobs as jobs_module
import httpx
import pytest
import pytest_asyncio
from conftest import build_app
from db.engine import dispose_engine, get_engine, ping
from db.models import SQLModel
from worker.workflows.bass_generation import generate_bass_job


def wav_bytes() -> bytes:
    rate = 22050
    buffer = BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(rate)
        frames = bytearray()
        for index in range(rate * 2):
            value = int(0.2 * 32767 * math.sin(2 * math.pi * 82.4069 * index / rate))
            frames.extend(struct.pack("<h", value))
        output.writeframes(frames)
    return buffer.getvalue()


@pytest_asyncio.fixture(autouse=True)
async def database_schema():
    await dispose_engine()
    if not await ping():
        pytest.skip("Postgres is not available")
    async with get_engine().begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    yield
    await dispose_engine()


@pytest.fixture
def workflow_stub(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_start(*args, **kwargs) -> None:
        return None

    monkeypatch.setattr(jobs_module, "start_workflow", fake_start)


def api_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=build_app()),
        base_url="http://test",
    )


@pytest.mark.asyncio
async def test_bass_job_flow(workflow_stub: None) -> None:
    async with api_client() as client:
        response = await client.post(
            "/api/bass/jobs",
            files={"file": ("test.wav", wav_bytes(), "audio/wav")},
        )
        assert response.status_code == 202
        job_id = response.json()["id"]
        await generate_bass_job(job_id)
        ready = await client.get(f"/api/bass/jobs/{job_id}")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"
        result = ready.json()["result"]
        assert result["notes"]
        updated = await client.put(f"/api/bass/jobs/{job_id}", json=result)
        assert updated.status_code == 200
        midi = await client.get(f"/api/bass/jobs/{job_id}/midi")
        assert midi.status_code == 200
        assert midi.content.startswith(b"MThd")
        musicxml = await client.get(f"/api/bass/jobs/{job_id}/musicxml")
        assert musicxml.status_code == 200
        assert musicxml.content.startswith(b"<?xml")


@pytest.mark.asyncio
async def test_tunings_and_file_validation() -> None:
    async with api_client() as client:
        tunings = await client.get("/api/bass/tunings")
        assert tunings.status_code == 200
        assert len(tunings.json()) == 3
        invalid = await client.post(
            "/api/bass/jobs",
            files={"file": ("test.txt", b"text", "text/plain")},
        )
        assert invalid.status_code == 415
