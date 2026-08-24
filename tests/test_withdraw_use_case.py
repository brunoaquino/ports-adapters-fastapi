from __future__ import annotations

from datetime import UTC, datetime

import pytest

from enrollment.application import EnrollApplicant, GetEnrollment, WithdrawEnrollment
from enrollment.application.port.inbound import EnrollCommand
from enrollment.domain import Cohort, EnrollmentNotFound, EnrollmentStatus, InvalidEnrollmentState
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId
from tests.fakes import FakeClock, FakeCohortCatalog, FakeEnrollmentRepository, SequentialIds

COHORT = CohortId("cohort-sre-lab")


def _wired(*, capacity: int = 1) -> tuple[EnrollApplicant, WithdrawEnrollment, GetEnrollment, FakeClock]:
    store = FakeEnrollmentRepository()
    catalog = FakeCohortCatalog(Cohort(id=COHORT, capacity=capacity))
    clock = FakeClock(datetime(2026, 8, 24, 9, 0, tzinfo=UTC))
    ids = SequentialIds()
    return (
        EnrollApplicant(store, catalog, clock, ids),
        WithdrawEnrollment(store, clock),
        GetEnrollment(store),
        clock,
    )


def test_withdraw_confirmed_promotes_oldest_waitlisted() -> None:
    enroll, withdraw, get_enrollment, clock = _wired(capacity=1)
    first = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    clock.advance(60)
    second = enroll.execute(EnrollCommand(COHORT, ApplicantId("bia")))
    clock.advance(60)
    third = enroll.execute(EnrollCommand(COHORT, ApplicantId("caio")))

    assert first.status is EnrollmentStatus.CONFIRMED
    assert second.status is EnrollmentStatus.WAITLISTED
    assert third.status is EnrollmentStatus.WAITLISTED

    withdrawn = withdraw.execute(EnrollmentId(first.enrollment_id))
    assert withdrawn.status is EnrollmentStatus.WITHDRAWN

    promoted = get_enrollment.execute(EnrollmentId(second.enrollment_id))
    still_waiting = get_enrollment.execute(EnrollmentId(third.enrollment_id))
    assert promoted.status is EnrollmentStatus.CONFIRMED
    assert still_waiting.status is EnrollmentStatus.WAITLISTED


def test_withdraw_waitlisted_does_not_promote() -> None:
    enroll, withdraw, get_enrollment, _clock = _wired(capacity=1)
    confirmed = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    waiting = enroll.execute(EnrollCommand(COHORT, ApplicantId("bia")))

    withdraw.execute(EnrollmentId(waiting.enrollment_id))
    still_confirmed = get_enrollment.execute(EnrollmentId(confirmed.enrollment_id))
    assert still_confirmed.status is EnrollmentStatus.CONFIRMED


def test_withdraw_twice_is_invalid() -> None:
    enroll, withdraw, _get, _clock = _wired(capacity=2)
    view = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    withdraw.execute(EnrollmentId(view.enrollment_id))
    with pytest.raises(InvalidEnrollmentState):
        withdraw.execute(EnrollmentId(view.enrollment_id))


def test_withdraw_unknown_enrollment() -> None:
    _enroll, withdraw, _get, _clock = _wired()
    with pytest.raises(EnrollmentNotFound):
        withdraw.execute(EnrollmentId("missing"))


def test_withdrawn_applicant_may_enroll_again() -> None:
    enroll, withdraw, _get, _clock = _wired(capacity=2)
    first = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    withdraw.execute(EnrollmentId(first.enrollment_id))
    again = enroll.execute(EnrollCommand(COHORT, ApplicantId("ana")))
    assert again.status is EnrollmentStatus.CONFIRMED
    assert again.enrollment_id != first.enrollment_id
