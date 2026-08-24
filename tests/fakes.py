from __future__ import annotations

from datetime import datetime, timedelta

from enrollment.domain import Cohort, Enrollment, EnrollmentStatus
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


class FakeEnrollmentRepository:
    """In-test double. Holds aggregates. Not the production memory adapter."""

    def __init__(self) -> None:
        self.items: dict[str, Enrollment] = {}

    def save(self, enrollment: Enrollment) -> None:
        self.items[enrollment.id.value] = enrollment

    def get(self, enrollment_id: EnrollmentId) -> Enrollment | None:
        return self.items.get(enrollment_id.value)

    def find_active(self, cohort_id: CohortId, applicant_id: ApplicantId) -> Enrollment | None:
        for enrollment in self.items.values():
            if (
                enrollment.cohort_id == cohort_id
                and enrollment.applicant_id == applicant_id
                and enrollment.is_active()
            ):
                return enrollment
        return None

    def count_confirmed(self, cohort_id: CohortId) -> int:
        return sum(
            1
            for enrollment in self.items.values()
            if enrollment.cohort_id == cohort_id and enrollment.status is EnrollmentStatus.CONFIRMED
        )

    def next_waitlisted(self, cohort_id: CohortId) -> Enrollment | None:
        waiting = [
            enrollment
            for enrollment in self.items.values()
            if enrollment.cohort_id == cohort_id and enrollment.status is EnrollmentStatus.WAITLISTED
        ]
        if not waiting:
            return None
        return min(waiting, key=lambda enrollment: enrollment.enrolled_at)


class FakeCohortCatalog:
    def __init__(self, *cohorts: Cohort) -> None:
        self._cohorts = {cohort.id.value: cohort for cohort in cohorts}

    def get(self, cohort_id: CohortId) -> Cohort | None:
        return self._cohorts.get(cohort_id.value)


class FakeClock:
    def __init__(self, instant: datetime) -> None:
        self._instant = instant

    def now(self) -> datetime:
        return self._instant

    def advance(self, seconds: int) -> None:
        self._instant = self._instant + timedelta(seconds=seconds)


class SequentialIds:
    def __init__(self, prefix: str = "enr") -> None:
        self._prefix = prefix
        self._n = 0

    def new_enrollment_id(self) -> EnrollmentId:
        self._n += 1
        return EnrollmentId(f"{self._prefix}-{self._n}")
