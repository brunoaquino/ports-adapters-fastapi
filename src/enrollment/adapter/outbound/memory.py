from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from enrollment.domain import Cohort, Enrollment, EnrollmentStatus
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


@dataclass(slots=True)
class EnrollmentRecord:
    enrollment_id: str
    cohort_id: str
    applicant_id: str
    status: str
    enrolled_at: datetime
    withdrawn_at: datetime | None


class InMemoryEnrollmentRepository:
    """Outbound adapter. Stores a record, not the aggregate."""

    def __init__(self) -> None:
        self._rows: dict[str, EnrollmentRecord] = {}

    def save(self, enrollment: Enrollment) -> None:
        self._rows[enrollment.id.value] = EnrollmentRecord(
            enrollment_id=enrollment.id.value,
            cohort_id=enrollment.cohort_id.value,
            applicant_id=enrollment.applicant_id.value,
            status=enrollment.status.value,
            enrolled_at=enrollment.enrolled_at,
            withdrawn_at=enrollment.withdrawn_at,
        )

    def get(self, enrollment_id: EnrollmentId) -> Enrollment | None:
        row = self._rows.get(enrollment_id.value)
        return None if row is None else self._to_domain(row)

    def find_active(self, cohort_id: CohortId, applicant_id: ApplicantId) -> Enrollment | None:
        for row in self._rows.values():
            if (
                row.cohort_id == cohort_id.value
                and row.applicant_id == applicant_id.value
                and row.status in {EnrollmentStatus.CONFIRMED.value, EnrollmentStatus.WAITLISTED.value}
            ):
                return self._to_domain(row)
        return None

    def count_confirmed(self, cohort_id: CohortId) -> int:
        return sum(
            1
            for row in self._rows.values()
            if row.cohort_id == cohort_id.value and row.status == EnrollmentStatus.CONFIRMED.value
        )

    def next_waitlisted(self, cohort_id: CohortId) -> Enrollment | None:
        waiting = [
            row
            for row in self._rows.values()
            if row.cohort_id == cohort_id.value and row.status == EnrollmentStatus.WAITLISTED.value
        ]
        if not waiting:
            return None
        oldest = min(waiting, key=lambda row: row.enrolled_at)
        return self._to_domain(oldest)

    @staticmethod
    def _to_domain(row: EnrollmentRecord) -> Enrollment:
        return Enrollment(
            id=EnrollmentId(row.enrollment_id),
            cohort_id=CohortId(row.cohort_id),
            applicant_id=ApplicantId(row.applicant_id),
            status=EnrollmentStatus(row.status),
            enrolled_at=row.enrolled_at,
            withdrawn_at=row.withdrawn_at,
        )


class InMemoryCohortCatalog:
    def __init__(self, cohorts: list[Cohort] | None = None) -> None:
        self._cohorts = {cohort.id.value: cohort for cohort in (cohorts or [])}

    def get(self, cohort_id: CohortId) -> Cohort | None:
        return self._cohorts.get(cohort_id.value)
