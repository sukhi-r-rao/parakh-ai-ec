"""Jobs, results, ownership, deletion, retention and rate limiting.

These use pasted text, so they need no media decoders.
"""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

import media
from app.config import get_settings
from app.db.models import Analysis, AuditLog, File
from app.db.session import get_engine
from app.services import analyses, mock_detectors, queue
from app.services.analyses import delete_expired


def submit(client: TestClient, text: str = "") -> dict:
    response = client.post("/api/v1/analyze/text", json={"text": text or media.words(60)})
    assert response.status_code in (200, 202), response.text
    return response.json()


def token(created: dict) -> dict:
    return {"X-Analysis-Token": created["access_token"]}


def test_text_pasted_returns_result_directly(client: TestClient) -> None:
    created = submit(client)
    assert created["result"]["modality"] == "text"
    assert created["result"]["findings"][0]["warnings"] == ["mock_result"]


def test_text_49_words_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/analyze/text", json={"text": media.words(49)})
    assert response.json()["error"]["code"] == "TEXT_TOO_SHORT"


def test_text_more_than_10000_words_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/analyze/text", json={"text": media.words(10_001)})
    assert response.json()["error"]["code"] == "INVALID_INPUT"


@pytest.mark.parametrize("body", [b"not json", b"{}", b'{"text": 5}', b'["a"]'])
def test_text_bad_body_rejected(client: TestClient, body: bytes) -> None:
    response = client.post(
        "/api/v1/analyze/text", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.json()["error"]["code"] == "INVALID_INPUT"


def test_jobs_report_completion(client: TestClient) -> None:
    created = submit(client)
    job = client.get(f"/api/v1/jobs/{created['job_id']}", headers=token(created)).json()
    assert job == {
        "status": "complete",
        "progress_pct": 100,
        "stage": "complete",
        "analysis_id": created["analysis_id"],
        "error_code": None,
    }


def test_jobs_queued_answers_202(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(queue, "dispatch", lambda *_: None)
    monkeypatch.setattr(get_settings(), "sync_wait_seconds", 0)
    response = client.post("/api/v1/analyze/text", json={"text": media.words(60)})
    assert response.status_code == 202
    assert response.json()["result"] is None
    url = f"/api/v1/analyses/{response.json()['analysis_id']}"
    assert client.get(url, headers=token(response.json())).status_code == 404


def test_jobs_failure_is_reported(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def explode(digest: str) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(mock_detectors, "text", explode)
    response = client.post("/api/v1/analyze/text", json={"text": media.words(60)})
    assert response.status_code == 202
    created = response.json()
    job = client.get(f"/api/v1/jobs/{created['job_id']}", headers=token(created)).json()
    assert (job["status"], job["error_code"]) == ("failed", "INTERNAL_ERROR")
    result = client.get(f"/api/v1/analyses/{created['analysis_id']}", headers=token(created))
    assert result.json()["overall"]["label"] == "failed"


@pytest.mark.parametrize("path", ["/api/v1/analyses/{a}", "/api/v1/jobs/{j}"])
def test_privacy_user_cannot_read_another_users_analysis(client: TestClient, path: str) -> None:
    mine, theirs = submit(client), submit(client)
    url = path.format(a=theirs["analysis_id"], j=theirs["job_id"])
    assert client.get(url).status_code == 404
    assert client.get(url, headers=token(mine)).status_code == 404
    assert client.get(url, headers=token(theirs)).status_code == 200


def test_privacy_assets_and_delete_need_the_token(client: TestClient, storage) -> None:
    mine, theirs = submit(client), submit(client)
    name = next(k for k in storage.objects if k.startswith(theirs["analysis_id"])).split("/")[-1]
    url = f"/api/v1/analyses/{theirs['analysis_id']}"
    assert client.get(f"{url}/assets/{name}", headers=token(mine)).status_code == 404
    assert client.delete(url, headers=token(mine)).status_code == 404
    assert client.get(f"{url}/assets/{name}", headers=token(theirs)).status_code == 200
    # A name from another analysis is not served through your own.
    own = f"/api/v1/analyses/{mine['analysis_id']}/assets/{name}"
    assert client.get(own, headers=token(mine)).status_code == 404


def test_privacy_delete_removes_all_files(client: TestClient, storage) -> None:
    created = submit(client)
    url = f"/api/v1/analyses/{created['analysis_id']}"
    assert storage.objects
    assert client.delete(url, headers=token(created)).status_code == 204
    assert storage.objects == {}
    assert client.get(url, headers=token(created)).status_code == 404
    with Session(get_engine()) as session:
        assert session.scalars(select(File)).all() == []
        assert session.scalars(select(AuditLog)).one().action == "analysis.delete"


def test_privacy_file_deleted_after_expiry(client: TestClient, storage) -> None:
    submit(client)
    with Session(get_engine()) as session:
        assert delete_expired(session, storage) == 0
        later = datetime.now(UTC) + timedelta(hours=get_settings().retention_hours, minutes=1)
        assert delete_expired(session, storage, now=later) == 1
        assert session.scalars(select(Analysis)).all() == []
    assert storage.objects == {}


def test_privacy_old_input_file_removed_but_analysis_kept(client: TestClient, storage) -> None:
    submit(client)
    with Session(get_engine()) as session:
        session.scalars(select(File)).one().delete_after = datetime.now(UTC)
        session.commit()
        assert delete_expired(session, storage) == 1
        assert len(session.scalars(select(Analysis)).all()) == 1
    assert storage.objects == {}


def test_privacy_logs_contain_no_input_text(
    client: TestClient, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(digest: str) -> None:
        raise RuntimeError("detector broke")

    monkeypatch.setattr(mock_detectors, "text", explode)
    with caplog.at_level(logging.DEBUG, logger="app"):
        submit(client, media.words(55) + " zebrasecret")
    assert "failed" in caplog.text
    assert "zebrasecret" not in caplog.text


def test_privacy_token_is_stored_only_as_a_hash(client: TestClient) -> None:
    created = submit(client)
    with Session(get_engine()) as session:
        stored = session.get(Analysis, created["analysis_id"])
        assert stored is not None
        assert stored.access_token_hash != created["access_token"]
        assert len(created["access_token"]) >= 43  # 32 random bytes


def test_security_rate_limit_shared_across_upload_routes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "analyze_rate_limit", "2/hour")
    submit(client)
    client.post("/api/v1/analyze/image", files={"file": ("a.exe", b"x")})
    response = client.post("/api/v1/analyze/text", json={"text": media.words(60)})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"


@pytest.mark.parametrize("route", ["image", "audio", "video"])
def test_security_no_worker_returns_503(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, route: str
) -> None:
    monkeypatch.undo()
    monkeypatch.setattr(queue, "_cache", (0.0, set()))
    monkeypatch.setattr(queue.health, "check_workers", lambda: set())
    response = client.post(f"/api/v1/analyze/{route}", files={"file": ("a.png", b"x")})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_privacy_dispatch_failure_leaves_nothing_behind(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, storage
) -> None:
    def refuse(*_: object) -> None:
        raise queue._unavailable()

    monkeypatch.setattr(queue, "dispatch", refuse)
    response = client.post("/api/v1/analyze/text", json={"text": media.words(60)})
    assert response.status_code == 503
    assert storage.objects == {}
    with Session(get_engine()) as session:
        assert session.scalars(select(Analysis)).all() == []


def test_limits_are_published(client: TestClient) -> None:
    body = client.get("/api/v1/limits").json()
    assert body["video"]["max_bytes"] == 100 * 1024**2
    assert "opus" in body["audio"]["extensions"]


def test_analysis_cancelled_before_it_runs_is_skipped(client: TestClient, storage) -> None:
    with Session(get_engine()) as session:
        from app.services import pipeline

        pipeline.run(session, storage, "an_missing")
        assert analyses.files_of(session, "an_missing") == []
