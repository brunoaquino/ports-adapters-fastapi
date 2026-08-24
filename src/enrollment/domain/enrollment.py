from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from enrollment.domain.exceptions import InvalidEnrollmentState
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


class EnrollmentStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    WAITLISTED = "WAITLISTED"
    WITHDRAWN = "WITHDRAWN"


@dataclass(slots=True)
class Enrollment:
    id: EnrollmentId
    cohort_id: CohortId
    applicant_id: ApplicantId
    status: EnrollmentStatus
    enrolled_at: datetime
    withdrawn_at: datetime | None = None

    @classmethod
    def open(
        cls,
        *,
        enrollment_id: EnrollmentId,
        cohort_id: CohortId,
        applicant_id: ApplicantId,
        status: EnrollmentStatus,
        at: datetime,
    ) -> Enrollment:
        if status is EnrollmentStatus.WITHDRAWN:
            raise InvalidEnrollmentState(
                enrollment_id.value, "an enrollment cannot open as withdrawn"
            )
        return cls(
            id=enrollment_id,
            cohort_id=cohort_id,
            applicant_id=applicant_id,
            status=status,
            enrolled_at=at,
        )

    def is_active(self) -> bool:
        return self.status in {EnrollmentStatus.CONFIRMED, EnrollmentStatus.WAITLISTED}

    def withdraw(self, at: datetime) -> None:
        if self.status is EnrollmentStatus.WITHDRAWN:
            raise InvalidEnrollmentState(
                self.id.value, "enrollment is already withdrawn"
            )
        self.status = EnrollmentStatus.WITHDRAWN
        self.withdrawn_at = at

    def confirm_from_waitlist(self) -> None:
        if self.status is not EnrollmentStatus.WAITLISTED:
            raise InvalidEnrollmentState(
                self.id.value,
                f"only a waitlisted enrollment can be promoted, not {self.status.value}",
            )
        self.status = EnrollmentStatus.CONFIRMED
