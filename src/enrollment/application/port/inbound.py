from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from enrollment.domain import Enrollment, EnrollmentStatus
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


@dataclass(frozen=True, slots=True)
class EnrollCommand:
    cohort_id: CohortId
    applicant_id: ApplicantId


@dataclass(frozen=True, slots=True)
class EnrollmentView:
    enrollment_id: str
    cohort_id: str
    applicant_id: str
    status: EnrollmentStatus
    enrolled_at: datetime
    withdrawn_at: datetime | None

    @classmethod
    def from_enrollment(cls, enrollment: Enrollment) -> EnrollmentView:
        return cls(
            enrollment_id=enrollment.id.value,
            cohort_id=enrollment.cohort_id.value,
            applicant_id=enrollment.applicant_id.value,
            status=enrollment.status,
            enrolled_at=enrollment.enrolled_at,
            withdrawn_at=enrollment.withdrawn_at,
        )


class EnrollApplicantUseCase(Protocol):
    def execute(self, command: EnrollCommand) -> EnrollmentView: ...


class WithdrawEnrollmentUseCase(Protocol):
    def execute(self, enrollment_id: EnrollmentId) -> EnrollmentView: ...


class GetEnrollmentUseCase(Protocol):
    def execute(self, enrollment_id: EnrollmentId) -> EnrollmentView: ...
