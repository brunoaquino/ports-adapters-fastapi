from __future__ import annotations

import inspect
from datetime import UTC, datetime

import pytest

from enrollment.application import EnrollApplicant
from enrollment.application.port.inbound import EnrollCommand
from enrollment.domain import Cohort, CohortNotFound, DuplicateEnrollment, EnrollmentStatus
from enrollment.domain.ids import ApplicantId, CohortId
from tests.fakes import FakeClock, FakeCohortCatalog, FakeEnrollmentRepository, SequentialIds

COHORT = CohortId("cohort-python-101")


def _use_case(
    *,
    capacity: int = 2,
    clock: FakeClock | None = None,
) -> tuple[EnrollApplicant, FakeEnrollmentRepository]:
    store = FakeEnrollmentRepository()
    catalog = FakeCohortCatalog(Cohort(id=COHORT, capacity=capacity))
    enroll = EnrollApplicant(
        store,
        catalog,
        clock or FakeClock(datetime(2026, 8, 24, 12, 0, tzinfo=UTC)),
        SequentialIds(),
    )
    return enroll, store


def test_first_applicants_are_confirmed_until_capacity() -> None:
    enroll, _store = _use_case(capacity=2)
    first = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    second = enroll.execute(EnrollCommand(COHORT, ApplicantId("bia")))
    third = enroll.execute(EnrollCommand(COHORT, ApplicantId("caio")))

    assert first.status is EnrollmentStatus.CONFIRMED
    assert second.status is EnrollmentStatus.CONFIRMED
    assert third.status is EnrollmentStatus.WAITLISTED
    assert third.enrollment_id == "enr-3"


def test_same_applicant_cannot_enroll_twice_while_active() -> None:
    enroll, _store = _use_case(capacity=4)
    enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    with pytest.raises(DuplicateEnrollment):
        enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))


def test_unknown_cohort_is_not_found() -> None:
    enroll, _store = _use_case()
    with pytest.raises(CohortNotFound):
        enroll.execute(EnrollCommand(CohortId("missing"), ApplicantId("ana")))


def test_use_case_does_not_import_fastapi() -> None:
    import enrollment.application.enroll_applicant as module

    assert "fastapi" not in module.__dict__
    source = inspect.getsource(module)
    assert "fastapi" not in source
    assert "sqlalchemy" not in source
