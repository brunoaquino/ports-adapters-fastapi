from __future__ import annotations

from enrollment.application.port.inbound import EnrollmentView
from enrollment.application.port.outbound import EnrollmentRepository
from enrollment.domain import EnrollmentNotFound
from enrollment.domain.ids import EnrollmentId


class GetEnrollment:
    def __init__(self, enrollments: EnrollmentRepository) -> None:
        self._enrollments = enrollments

    def execute(self, enrollment_id: EnrollmentId) -> EnrollmentView:
        enrollment = self._enrollments.get(enrollment_id)
        if enrollment is None:
            raise EnrollmentNotFound(enrollment_id.value)
        return EnrollmentView.from_enrollment(enrollment)
