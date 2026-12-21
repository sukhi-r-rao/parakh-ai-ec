"""Feedback and the admin review queue."""

import pytest
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.models import User, UserRole
from app.db.session import get_engine

pytestmark = pytest.mark.usefixtures("database")
TEXT = {"text": "This is an ordinary sentence for testing feedback and the review queue. " * 20}


def _sign_up(client, email):
    body = {"email": email, "password": "local-test-only-1"}
    token = client.post("/api/v1/auth/register", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_admin(email):
    with Session(get_engine()) as session:
        session.execute(update(User).where(User.email == email).values(role=UserRole.ADMIN))
        session.commit()


def test_feedback_reaches_the_admin_queue(client):
    created = client.post("/api/v1/analyze/text", json=TEXT).json()
    own = {"X-Analysis-Token": created["access_token"]}
    path = f"/api/v1/analyses/{created['analysis_id']}/feedback"
    body = {"verdict": "wrong", "comment": "  It is my own writing.  ", "allow_training": False}

    assert client.post(path, json=body).status_code == 404  # not the owner
    assert client.post(path, json=body, headers=own).status_code == 204
    assert client.post(path, json={"verdict": "maybe"}, headers=own).status_code == 400

    _sign_up(client, "someone@example.test")
    admin = _sign_up(client, "admin@example.test")
    _make_admin("admin@example.test")
    queue = client.get("/api/v1/admin/feedback", headers=admin).json()
    assert queue["total"] == 1
    item = queue["items"][0]
    assert (item["verdict"], item["comment"], item["modality"]) == (
        "wrong",
        "It is my own writing.",
        "text",
    )
    assert client.get("/api/v1/admin/feedback?verdict=right", headers=admin).json()["total"] == 0

    # Only a person who allowed it can have their file added to the training data.
    patch = f"/api/v1/admin/feedback/{item['id']}"
    assert (
        client.patch(patch, json={"status": "added_to_dataset"}, headers=admin).status_code == 400
    )
    assert client.patch(patch, json={"status": "reviewed"}, headers=admin).status_code == 204
    reviewed = client.get("/api/v1/admin/feedback?status=reviewed", headers=admin).json()
    assert reviewed["total"] == 1
    status = client.get("/api/v1/admin/status", headers=admin).json()
    assert {m["task"] for m in status["models"]} >= {"Text", "Voice and audio"}


def test_admin_pages_are_for_admins(client):
    assert client.get("/api/v1/admin/feedback").status_code == 401
    ordinary = _sign_up(client, "plain@example.test")
    assert client.get("/api/v1/admin/feedback", headers=ordinary).status_code == 403
    assert client.get("/api/v1/admin/status", headers=ordinary).status_code == 403
