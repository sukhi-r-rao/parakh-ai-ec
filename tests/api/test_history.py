"""History and ownership for signed-in users."""

import pytest

pytestmark = pytest.mark.usefixtures("database")


def _sign_up(client, email):
    body = {"email": email, "password": "local-test-only-1"}
    token = client.post("/api/v1/auth/register", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_history_holds_only_your_own_checks(client):
    mine = _sign_up(client, "one@example.test")
    other = _sign_up(client, "two@example.test")
    text = {"text": "This is an ordinary sentence for testing the history list. " * 20}
    created = client.post("/api/v1/analyze/text", json=text, headers=mine).json()
    client.post("/api/v1/analyze/text", json=text)  # anonymous: in nobody's history
    path = f"/api/v1/analyses/{created['analysis_id']}"

    listing = client.get("/api/v1/analyses", headers=mine).json()
    assert [item["analysis_id"] for item in listing["items"]] == [created["analysis_id"]]
    assert listing["total"] == 1
    assert client.get("/api/v1/analyses", headers=other).json()["total"] == 0
    assert client.get("/api/v1/analyses?modality=image", headers=mine).json()["total"] == 0
    assert client.delete(path, headers=other).status_code == 404
    assert client.delete(path, headers=mine).status_code == 204
    assert client.get("/api/v1/analyses", headers=mine).json()["total"] == 0


def test_history_needs_a_valid_sign_in(client):
    assert client.get("/api/v1/analyses").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/v1/analyses", headers=bad).status_code == 401


def test_report_is_a_pdf_for_the_owner_only(client):
    text = {"text": "This is an ordinary sentence for testing the report download. " * 20}
    created = client.post("/api/v1/analyze/text", json=text).json()
    path = f"/api/v1/analyses/{created['analysis_id']}/report"

    report = client.get(path, headers={"X-Analysis-Token": created["access_token"]})
    assert report.status_code == 200
    assert report.headers["content-type"] == "application/pdf"
    assert report.content.startswith(b"%PDF")
    assert client.get(path).status_code == 404
    assert client.get(path, headers={"X-Analysis-Token": "wrong"}).status_code == 404
