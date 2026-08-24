from __future__ import annotations

from datetime import datetime
from typing import Protocol

from enrollment.domain import Cohort, Enrollment
from enrollment.domain.ids import ApplicantId, CohortId, EnrollmentId


class EnrollmentRepository(Protocol):
    def save(self, enrollment: Enrollment) -> None: ...

    def get(self, enrollment_id: EnrollmentId) -> Enrollment | None: ...

    def find_active(self, cohort_id: CohortId, applicant_id: ApplicantId) -> Enrollment | None: ...

    def count_confirmed(self, cohort_id: CohortId) -> int: ...

    def next_waitlisted(self, cohort_id: CohortId) -> Enrollment | None: ...


class CohortCatalog(Protocol):
    def get(self, cohort_id: CohortId) -> Cohort | None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class IdGenerator(Protocol):
    def new_enrollment_id(self) -> EnrollmentId: ...
