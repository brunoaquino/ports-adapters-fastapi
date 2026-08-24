from __future__ import annotations

from datetime import UTC, datetime

from fastapi.testclient import TestClient

from enrollment.composition import create_app
from enrollment.domain import Cohort
from enrollment.domain.ids import CohortId
from tests.fakes import FakeClock, FakeCohortCatalog, FakeEnrollmentRepository, SequentialIds


def _client() -> TestClient:
    return TestClient(
        create_app(
            enrollments=FakeEnrollmentRepository(),
            catalog=FakeCohortCatalog(Cohort(id=CohortId("cohort-python-101"), capacity=1)),
            clock=FakeClock(datetime(2026, 8, 24, 15, 0, tzinfo=UTC)),
            ids=SequentialIds(),
        )
    )


def test_health() -> None:
    response = _client().get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_enroll_get_and_conflict_over_http() -> None:
    client = _client()
    created = client.post(
        "/v1/enrollments",
        json={"cohort_id": "cohort-python-101", "applicant_id": "ana"},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "CONFIRMED"
    assert body["enrollment_id"] == "enr-1"

    fetched = client.get("/v1/enrollments/enr-1")
    assert fetched.status_code == 200
    assert fetched.json()["applicant_id"] == "ana"

    duplicate = client.post(
        "/v1/enrollments",
        json={"cohort_id": "cohort-python-101", "applicant_id": "ana"},
    )
    assert duplicate.status_code == 409

    waitlisted = client.post(
        "/v1/enrollments",
        json={"cohort_id": "cohort-python-101", "applicant_id": "bia"},
    )
    assert waitlisted.status_code == 201
    assert waitlisted.json()["status"] == "WAITLISTED"


def test_unknown_cohort_is_404() -> None:
    response = _client().post(
        "/v1/enrollments",
        json={"cohort_id": "missing", "applicant_id": "ana"},
    )
    assert response.status_code == 404


def test_withdraw_then_second_withdraw_is_409() -> None:
    client = _client()
    created = client.post(
        "/v1/enrollments",
        json={"cohort_id": "cohort-python-101", "applicant_id": "ana"},
    )
    enrollment_id = created.json()["enrollment_id"]
    first = client.post(f"/v1/enrollments/{enrollment_id}/withdraw")
    assert first.status_code == 200
    assert first.json()["status"] == "WITHDRAWN"
    second = client.post(f"/v1/enrollments/{enrollment_id}/withdraw")
    assert second.status_code == 409
