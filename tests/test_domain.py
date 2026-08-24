from __future__ import annotations

from datetime import UTC, datetime

import pytest

from enrollment.domain import Cohort, Enrollment, EnrollmentStatus, InvalidEnrollmentState
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


def _enrollment(status: EnrollmentStatus = EnrollmentStatus.CONFIRMED) -> Enrollment:
    return Enrollment.open(
        enrollment_id=EnrollmentId("enr-1"),
        cohort_id=CohortId("cohort-python-101"),
        applicant_id=ApplicantId("app-1"),
        status=status,
        at=datetime(2026, 8, 24, 12, 0, tzinfo=UTC),
    )


def test_cohort_rejects_zero_capacity() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        Cohort(id=CohortId("c"), capacity=0)


def test_cohort_has_seat_until_capacity() -> None:
    cohort = Cohort(id=CohortId("c"), capacity=2)
    assert cohort.has_seat(0) is True
    assert cohort.has_seat(1) is True
    assert cohort.has_seat(2) is False


def test_cannot_open_as_withdrawn() -> None:
    with pytest.raises(InvalidEnrollmentState):
        Enrollment.open(
            enrollment_id=EnrollmentId("enr-1"),
            cohort_id=CohortId("c"),
            applicant_id=ApplicantId("a"),
            status=EnrollmentStatus.WITHDRAWN,
            at=datetime(2026, 8, 24, 12, 0, tzinfo=UTC),
        )


def test_withdraw_then_withdraw_again_fails() -> None:
    enrollment = _enrollment()
    enrollment.withdraw(datetime(2026, 8, 24, 13, 0, tzinfo=UTC))
    assert enrollment.status is EnrollmentStatus.WITHDRAWN
    with pytest.raises(InvalidEnrollmentState, match="already withdrawn"):
        enrollment.withdraw(datetime(2026, 8, 24, 14, 0, tzinfo=UTC))


def test_only_waitlisted_can_be_promoted() -> None:
    confirmed = _enrollment(EnrollmentStatus.CONFIRMED)
    with pytest.raises(InvalidEnrollmentState, match="waitlisted"):
        confirmed.confirm_from_waitlist()

    waitlisted = _enrollment(EnrollmentStatus.WAITLISTED)
    waitlisted.confirm_from_waitlist()
    assert waitlisted.status is EnrollmentStatus.CONFIRMED
