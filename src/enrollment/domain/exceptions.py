from __future__ import annotations


class DomainError(Exception):
    """Base for policy failures the adapter can map to HTTP."""


class EnrollmentNotFound(DomainError):
    def __init__(self, enrollment_id: str) -> None:
        super().__init__(f"enrollment {enrollment_id} was not found")
        self.enrollment_id = enrollment_id


class CohortNotFound(DomainError):
    def __init__(self, cohort_id: str) -> None:
        super().__init__(f"cohort {cohort_id} was not found")
        self.cohort_id = cohort_id


class DuplicateEnrollment(DomainError):
    def __init__(self, cohort_id: str, applicant_id: str) -> None:
        super().__init__(
            f"applicant {applicant_id} already has an active enrollment in {cohort_id}"
        )
        self.cohort_id = cohort_id
        self.applicant_id = applicant_id


class InvalidEnrollmentState(DomainError):
    def __init__(self, enrollment_id: str, detail: str) -> None:
        super().__init__(detail)
        self.enrollment_id = enrollment_id
